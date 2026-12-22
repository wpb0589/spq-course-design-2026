#include "BeamReqBuilder.h"
#include "BeamSolverDriver.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QProcess>
#include <QProcessEnvironment>

namespace
{
    QString absoluteToWorkDir(const QString &workDir, const QString &path)
    {
        if (QDir::isAbsolutePath(path))
            return QDir::cleanPath(path);
        return QDir(workDir).absoluteFilePath(path);
    }

    bool ensureParentDir(const QString &filePath, QString *error)
    {
        const QString parent = QFileInfo(filePath).absolutePath();
        if (parent.isEmpty())
            return true;
        if (QDir().mkpath(parent))
            return true;
        if (error)
            *error = QStringLiteral("无法创建输出目录: %1").arg(QDir::toNativeSeparators(parent));
        return false;
    }
}

QJsonObject BeamReqBuilder::toRawJson(const BeamFormData &data)
{
    // 结构与 ui_params/presets.py 的 raw 同构；数值以字符串提交，由 validator.parse_number 统一解析与报错
    QJsonObject bridge;
    bridge.insert(QStringLiteral("type"), data.bridgeType);
    bridge.insert(QStringLiteral("L"), data.L.trimmed());
    bridge.insert(QStringLiteral("b"), data.b.trimmed());
    bridge.insert(QStringLiteral("h"), data.h.trimmed());
    bridge.insert(QStringLiteral("E"), data.E.trimmed());
    if (!data.nu.trimmed().isEmpty())
        bridge.insert(QStringLiteral("nu"), data.nu.trimmed());

    QJsonArray cases;
    for (const BeamCaseForm &c : data.cases)
    {
        QJsonObject obj;
        obj.insert(QStringLiteral("id"), c.id.trimmed());
        if (!c.name.trimmed().isEmpty())
            obj.insert(QStringLiteral("name"), c.name.trimmed());
        obj.insert(QStringLiteral("kind"), c.kind);
        if (c.kind == QStringLiteral("point"))
        {
            obj.insert(QStringLiteral("P"), c.P.trimmed());
            obj.insert(QStringLiteral("x"), c.x.trimmed());
        }
        else
        {
            obj.insert(QStringLiteral("q"), c.q.trimmed());
        }
        cases.append(obj);
    }

    QJsonObject solver;
    solver.insert(QStringLiteral("method"), data.method);
    solver.insert(QStringLiteral("n_points"), data.nPoints.trimmed());

    QJsonObject raw;
    raw.insert(QStringLiteral("bridge"), bridge);
    raw.insert(QStringLiteral("cases"), cases);
    raw.insert(QStringLiteral("solver"), solver);
    return raw;
}

BeamReqBuildResult BeamReqBuilder::build(const BeamFormData &data, const QString &workDir,
                                         const QString &rawPath, const QString &reqPath, int timeoutMs)
{
    BeamReqBuildResult r;
    r.rawPath = rawPath;
    r.reqPath = reqPath;

    const QString absWorkDir = QDir(workDir).absolutePath();
    const QString absRaw = absoluteToWorkDir(absWorkDir, rawPath);
    const QString absReq = absoluteToWorkDir(absWorkDir, reqPath);
    const QString reqCli = QDir(absWorkDir).absoluteFilePath(QStringLiteral("ui_params/req_cli.py"));

    if (!QFileInfo::exists(reqCli))
    {
        r.exitCode = 3;
        r.message = QStringLiteral("找不到参数校验脚本 ui_params/req_cli.py，工作目录: %1").arg(absWorkDir);
        return r;
    }

    QString error;
    if (!ensureParentDir(absRaw, &error) || !ensureParentDir(absReq, &error))
    {
        r.exitCode = 3;
        r.message = error;
        return r;
    }

    // 1. 写原始表单 JSON（UTF-8）
    {
        QFile file(absRaw);
        if (!file.open(QIODevice::WriteOnly | QIODevice::Truncate))
        {
            r.exitCode = 3;
            r.message = QStringLiteral("无法写入表单文件 %1：%2").arg(QDir::toNativeSeparators(absRaw), file.errorString());
            return r;
        }
        const QByteArray bytes = QJsonDocument(toRawJson(data)).toJson(QJsonDocument::Indented);
        file.write(bytes);
        file.close();
    }

    // 2. 外部进程：python ui_params/req_cli.py --spec <raw> --out <req>
    QProcess proc;
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.insert(QStringLiteral("PYTHONIOENCODING"), QStringLiteral("utf-8"));
    env.insert(QStringLiteral("PYTHONUTF8"), QStringLiteral("1"));
    proc.setProcessEnvironment(env);
    proc.setWorkingDirectory(absWorkDir);
    proc.setProcessChannelMode(QProcess::SeparateChannels);
    proc.start(BeamSolverDriver::pythonExecutable(),
               QStringList() << QStringLiteral("ui_params/req_cli.py")
                             << QStringLiteral("--spec") << absRaw
                             << QStringLiteral("--out") << absReq);
    if (!proc.waitForStarted(15000))
    {
        r.exitCode = 3;
        r.message = QStringLiteral("无法启动 Python 进程（请确认 python 在 PATH 中）：%1").arg(proc.errorString());
        return r;
    }
    if (!proc.waitForFinished(timeoutMs > 0 ? timeoutMs : 60000))
    {
        proc.kill();
        proc.waitForFinished(3000);
        r.exitCode = 3;
        r.message = QStringLiteral("参数校验进程超时（%1 ms）").arg(timeoutMs);
        r.stdoutText = QString::fromUtf8(proc.readAllStandardOutput());
        r.stderrText = QString::fromUtf8(proc.readAllStandardError());
        return r;
    }

    r.stdoutText = QString::fromUtf8(proc.readAllStandardOutput()).trimmed();
    r.stderrText = QString::fromUtf8(proc.readAllStandardError()).trimmed();
    if (proc.exitStatus() != QProcess::NormalExit)
    {
        r.exitCode = 3;
        r.message = QStringLiteral("参数校验进程异常退出");
        return r;
    }
    r.exitCode = proc.exitCode();
    r.ok = (r.exitCode == 0);
    if (r.ok)
    {
        const QString firstLine = r.stdoutText.section(QLatin1Char('\n'), 0, 0).trimmed();
        r.message = firstLine.isEmpty() ? QStringLiteral("已生成 req.json") : firstLine;
    }
    else
    {
        const QString detail = r.stderrText.isEmpty() ? r.stdoutText : r.stderrText;
        r.message = detail.isEmpty()
                        ? QStringLiteral("参数校验失败（退出码 %1）").arg(r.exitCode)
                        : detail;
    }
    return r;
}
