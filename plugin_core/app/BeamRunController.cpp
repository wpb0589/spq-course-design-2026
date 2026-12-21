#include "BeamRunController.h"
#include "BeamSolverDriver.h"

#include <QDir>
#include <QElapsedTimer>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonParseError>
#include <QJsonValue>
#include <cstdio>

namespace
{
    QString numText(const QJsonValue &v)
    {
        if (v.isDouble())
            return QString::number(v.toDouble(), 'g', 10);
        if (v.isString())
            return v.toString();
        return QStringLiteral("-");
    }

    QString findRepoRoot(const QString &startDir)
    {
        if (startDir.isEmpty()) return QString();
        QDir dir(startDir);
        for (int i = 0; i < 8; ++i)
        {
            if (QFileInfo::exists(dir.absoluteFilePath(QStringLiteral("model_solver/solve.py"))))
                return dir.absolutePath();
            if (!dir.cdUp())
                break;
        }
        return QString();
    }

    QString cleanDashes(QString s)
    {
        while (s.startsWith('-'))
            s.remove(0, 1);
        return s;
    }
}

BeamRunController::BeamRunController(int timeoutMs)
    : _timeoutMs(timeoutMs)
{
}

QString BeamRunController::optionValue(const QStringList &args, const QString &name, const QString &defaultValue)
{
    for (int i = 1; i < args.size(); ++i)
    {
        QString key = args.at(i);
        QString value;
        bool hasEq = false;
        const int eq = key.indexOf('=');
        if (eq > 0)
        {
            value = key.mid(eq + 1);
            key = key.left(eq);
            hasEq = true;
        }
        key = cleanDashes(key);
        if (key.compare(name, Qt::CaseInsensitive) != 0)
            continue;
        if (hasEq)
            return value;
        if (i + 1 < args.size())
            return args.at(i + 1);
    }
    return defaultValue;
}

QString BeamRunController::resolveWorkDir(const QStringList &args, const QString &appDirPath)
{
    const QString fromArg = optionValue(args, QStringLiteral("workdir"), QString());
    if (!fromArg.isEmpty())
        return QDir(fromArg).absolutePath();

    const QString fromEnv = qEnvironmentVariable("BEAMBRIDGE_WORKDIR");
    if (!fromEnv.isEmpty())
        return QDir(fromEnv).absolutePath();

    const QString fromCwd = findRepoRoot(QDir::currentPath());
    if (!fromCwd.isEmpty())
        return fromCwd;

    const QString fromApp = findRepoRoot(appDirPath);
    if (!fromApp.isEmpty())
        return fromApp;

    return QDir::currentPath();
}

void BeamRunController::writeStdout(const QString &text)
{
    const QByteArray bytes = text.toUtf8();
    fwrite(bytes.constData(), 1, static_cast<size_t>(bytes.size()), stdout);
    fflush(stdout);
}

void BeamRunController::writeStderr(const QString &text)
{
    const QByteArray bytes = text.toUtf8();
    fwrite(bytes.constData(), 1, static_cast<size_t>(bytes.size()), stderr);
    fflush(stderr);
}

BeamRunResult BeamRunController::run(const QString &reqPath, const QString &resPath, const QString &workDir)
{
    BeamRunResult r;
    QElapsedTimer totalTimer;
    totalTimer.start();

    const QDir wd(QDir(workDir).absolutePath());
    r.workDir = wd.absolutePath();
    r.reqPath = reqPath;
    r.resPath = resPath;

    auto finishFailure = [&r, &totalTimer](int code, const QString &msg)
    {
        r.ok = false;
        r.exitCode = code;
        r.message = msg;
        if (r.summary.isEmpty())
            r.summary = QStringLiteral("结论: %1（退出码 %2）").arg(msg).arg(code);
        else
            r.summary += QStringLiteral("\n结论: %1（退出码 %2）").arg(msg).arg(code);
        r.elapsedMs = totalTimer.elapsed();
        return r;
    };

    // 0. 校验工作目录（求解脚本存在）
    if (!QFileInfo::exists(wd.absoluteFilePath(QStringLiteral("model_solver/solve.py"))))
    {
        return finishFailure(3, QStringLiteral("找不到求解脚本 model_solver/solve.py，工作目录: %1（可用 -workdir 指定仓库根目录）").arg(r.workDir));
    }

    // 1. 读 req.json
    const QString reqAbs = QDir::isAbsolutePath(reqPath) ? QDir::cleanPath(reqPath) : wd.absoluteFilePath(reqPath);
    QFile reqFile(reqAbs);
    if (!reqFile.exists())
        return finishFailure(3, QStringLiteral("请求文件不存在: %1").arg(reqAbs));
    if (!reqFile.open(QIODevice::ReadOnly))
        return finishFailure(3, QStringLiteral("无法读取请求文件: %1（%2）").arg(reqAbs, reqFile.errorString()));

    const QByteArray reqBytes = reqFile.readAll();
    reqFile.close();

    QJsonParseError reqErr;
    const QJsonDocument reqDoc = QJsonDocument::fromJson(reqBytes, &reqErr);
    if (reqErr.error != QJsonParseError::NoError || !reqDoc.isObject())
    {
        return finishFailure(2, QStringLiteral("req.json 解析失败: %1").arg(reqErr.error != QJsonParseError::NoError ? reqErr.errorString() : QStringLiteral("顶层不是 JSON 对象")));
    }
    r.req = reqDoc.object();

    // 2. 准备输出目录，清理旧结果，避免误读陈旧 res.json
    const QString resAbs = QDir::isAbsolutePath(resPath) ? QDir::cleanPath(resPath) : wd.absoluteFilePath(resPath);
    const QFileInfo resInfo(resAbs);
    if (!QDir().mkpath(resInfo.absolutePath()))
        return finishFailure(3, QStringLiteral("无法创建结果目录: %1").arg(resInfo.absolutePath()));
    if (QFile::exists(resAbs) && !QFile::remove(resAbs))
        return finishFailure(3, QStringLiteral("无法清理旧结果文件: %1").arg(resAbs));

    // 3. 调用外部求解进程 python model_solver/solve.py --in ... --out ...
    BeamSolverDriver driver;
    QString solverOut;
    QString solverErr;
    bool timedOut = false;
    const int solverCode = driver.run(reqPath, resPath, wd.absolutePath(), _timeoutMs, &solverOut, &solverErr, &timedOut);
    r.solverExitCode = solverCode;
    r.solverOutput = solverOut;
    r.solverError = solverErr;

    QStringList lines;
    lines << QStringLiteral("工作目录: %1").arg(r.workDir);
    lines << QStringLiteral("请求文件: %1").arg(reqPath);
    lines << QStringLiteral("求解命令: python model_solver/solve.py --in %1 --out %2").arg(reqPath, resPath);
    lines << QStringLiteral("求解器退出码: %1").arg(solverCode);

    auto appendSolverLog = [&lines, &solverOut, &solverErr]()
    {
        if (!solverOut.trimmed().isEmpty())
            lines << QStringLiteral("求解器输出: %1").arg(solverOut.trimmed());
        if (!solverErr.trimmed().isEmpty())
            lines << QStringLiteral("求解器错误输出: %1").arg(solverErr.trimmed());
    };

    if (timedOut)
    {
        appendSolverLog();
        r.summary = lines.join('\n');
        return finishFailure(3, QStringLiteral("求解进程超时（超过 %1 ms），已终止").arg(_timeoutMs));
    }
    if (solverCode == BeamSolverDriver::StatusStartFailed || solverCode == BeamSolverDriver::StatusCrashed || solverCode < 0)
    {
        appendSolverLog();
        r.summary = lines.join('\n');
        return finishFailure(3, QStringLiteral("求解进程未能正常执行（状态码 %1）").arg(solverCode));
    }

    // 4. 读 res.json
    QFile resFile(resAbs);
    if (!resFile.exists())
    {
        appendSolverLog();
        r.summary = lines.join('\n');
        return finishFailure(3, QStringLiteral("求解器未生成结果文件 res.json（求解器退出码 %1）").arg(solverCode));
    }
    if (!resFile.open(QIODevice::ReadOnly))
    {
        appendSolverLog();
        r.summary = lines.join('\n');
        return finishFailure(3, QStringLiteral("无法读取结果文件: %1（%2）").arg(resAbs, resFile.errorString()));
    }
    const QByteArray resBytes = resFile.readAll();
    resFile.close();

    QJsonParseError resErr;
    const QJsonDocument resDoc = QJsonDocument::fromJson(resBytes, &resErr);
    if (resErr.error != QJsonParseError::NoError || !resDoc.isObject())
    {
        appendSolverLog();
        r.summary = lines.join('\n');
        return finishFailure(3, QStringLiteral("res.json 解析失败: %1").arg(resErr.error != QJsonParseError::NoError ? resErr.errorString() : QStringLiteral("顶层不是 JSON 对象")));
    }
    r.res = resDoc.object();

    // 5. 汇总结果
    const bool topOk = r.res.value(QStringLiteral("ok")).toBool(false);
    QString topErrorText;
    if (!topOk)
    {
        const QJsonObject er = r.res.value(QStringLiteral("error")).toObject();
        const QString code = er.value(QStringLiteral("code")).toString();
        const QString msg = er.value(QStringLiteral("message")).toString();
        if (!code.isEmpty() || !msg.isEmpty())
        {
            topErrorText = QStringLiteral("[%1] %2").arg(code, msg);
            lines << QStringLiteral("结果状态: ok=false | %1").arg(topErrorText);
        }
        else
        {
            lines << QStringLiteral("结果状态: ok=false");
        }
    }
    else
    {
        const QJsonObject bridge = r.res.value(QStringLiteral("bridge")).toObject();
        lines << QStringLiteral("桥型: %1 | L=%2 m | b=%3 m | h=%4 m | E=%5 Pa")
                     .arg(bridge.value(QStringLiteral("type")).toString(),
                          numText(bridge.value(QStringLiteral("L"))),
                          numText(bridge.value(QStringLiteral("b"))),
                          numText(bridge.value(QStringLiteral("h"))),
                          numText(bridge.value(QStringLiteral("E"))));
    }

    bool anyCaseFailed = false;
    QString firstCaseError;
    const QJsonArray results = r.res.value(QStringLiteral("results")).toArray();
    if (topOk && results.isEmpty())
    {
        anyCaseFailed = true;
        firstCaseError = QStringLiteral("res.json 中 results 为空");
        lines << firstCaseError;
    }
    for (const QJsonValue &val : results)
    {
        const QJsonObject item = val.toObject();
        const QString caseId = item.value(QStringLiteral("case_id")).toString();
        if (item.value(QStringLiteral("ok")).toBool(false))
        {
            const QJsonObject ex = item.value(QStringLiteral("extrema")).toObject();
            lines << QStringLiteral("工况 %1: 成功 | M_max=%2 N·m @ x=%3 m | w_max=%4 m @ x=%5 m | sigma_max=%6 Pa")
                         .arg(caseId,
                              numText(ex.value(QStringLiteral("M_max"))),
                              numText(ex.value(QStringLiteral("M_max_x"))),
                              numText(ex.value(QStringLiteral("w_max"))),
                              numText(ex.value(QStringLiteral("w_max_x"))),
                              numText(ex.value(QStringLiteral("sigma_max"))));
        }
        else
        {
            const QJsonObject er = item.value(QStringLiteral("error")).toObject();
            const QString errLine = QStringLiteral("工况 %1: 失败 | [%2] %3")
                                        .arg(caseId, er.value(QStringLiteral("code")).toString(),
                                             er.value(QStringLiteral("message")).toString());
            lines << errLine;
            if (!anyCaseFailed)
                firstCaseError = errLine;
            anyCaseFailed = true;
        }
    }
    appendSolverLog();

    r.ok = topOk && !anyCaseFailed && solverCode == 0;
    if (r.ok)
    {
        r.exitCode = 0;
        r.message = QStringLiteral("主流程完成：成功");
    }
    else
    {
        if (solverCode == 3)
            r.exitCode = 3;
        else if (solverCode == 2 || !topOk || anyCaseFailed)
            r.exitCode = 2;
        else
            r.exitCode = 3;

        if (!topErrorText.isEmpty())
            r.message = QStringLiteral("主流程失败：%1").arg(topErrorText);
        else if (anyCaseFailed)
            r.message = QStringLiteral("主流程失败：%1").arg(firstCaseError);
        else
            r.message = QStringLiteral("主流程失败：求解器退出码 %1").arg(solverCode);
    }
    lines << QStringLiteral("结论: %1（退出码 %2，耗时 %3 ms）").arg(r.message).arg(r.exitCode).arg(totalTimer.elapsed());
    r.summary = lines.join('\n');
    r.elapsedMs = totalTimer.elapsed();
    return r;
}
