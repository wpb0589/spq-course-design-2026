#include "BeamReqBuilder.h"
#include "BeamSolverDriver.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QProcess>
#include <QProcessEnvironment>

#include <cmath>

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

bool BeamReqBuilder::writeRawForm(const BeamFormData &data, const QString &workDir, const QString &rawPath, QString *error)
{
    const QString absWorkDir = QDir(workDir).absolutePath();
    const QString absRaw = absoluteToWorkDir(absWorkDir, rawPath);
    QString err;
    if (!ensureParentDir(absRaw, &err))
    {
        if (error) *error = err;
        return false;
    }
    QFile file(absRaw);
    if (!file.open(QIODevice::WriteOnly | QIODevice::Truncate))
    {
        if (error) *error = QStringLiteral("无法写入表单文件 %1：%2").arg(QDir::toNativeSeparators(absRaw), file.errorString());
        return false;
    }
    const QByteArray bytes = QJsonDocument(toRawJson(data)).toJson(QJsonDocument::Indented);
    file.write(bytes);
    file.close();
    return true;
}

BeamReqBuildResult BeamReqBuilder::runCli(const QString &workDir, const QString &rawPath, const QString &reqPath, int timeoutMs)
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
    if (!ensureParentDir(absReq, &error))
    {
        r.exitCode = 3;
        r.message = error;
        return r;
    }
    if (!QFileInfo::exists(absRaw))
    {
        r.exitCode = 3;
        r.message = QStringLiteral("表单文件不存在: %1").arg(QDir::toNativeSeparators(absRaw));
        return r;
    }

    // 外部进程：python ui_params/req_cli.py --spec <raw> --out <req>
    QProcess proc;
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.remove(QStringLiteral("PYTHONHOME"));   // 内嵌 Python37 的 HOME，不能传给外部 Python 3.x
    env.remove(QStringLiteral("PYTHONPATH"));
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

BeamReqBuildResult BeamReqBuilder::build(const BeamFormData &data, const QString &workDir,
                                         const QString &rawPath, const QString &reqPath, int timeoutMs)
{
    BeamReqBuildResult r;
    r.rawPath = rawPath;
    r.reqPath = reqPath;
    QString error;
    if (!writeRawForm(data, workDir, rawPath, &error))
    {
        r.exitCode = 3;
        r.message = error;
        return r;
    }
    return runCli(workDir, rawPath, reqPath, timeoutMs);
}

namespace
{
    // 预设 raw 中的数值（JSON number）转表单字符串：整数不带小数点/指数，其余保留足够精度
    QString presetNumberText(const QJsonValue &value)
    {
        if (value.isString())
            return value.toString();
        if (!value.isDouble())
            return QString();
        const double d = value.toDouble();
        if (d == 0.0)
            return QStringLiteral("0");
        if (std::fabs(d) < 1e15 && std::floor(d) == d)
            return QString::number(static_cast<qint64>(d));
        return QString::number(d, 'g', 15);
    }

    BeamFormData formFromPresetRaw(const QJsonObject &raw)
    {
        BeamFormData data;
        const QJsonObject bridge = raw.value(QStringLiteral("bridge")).toObject();
        if (bridge.contains(QStringLiteral("type")))
            data.bridgeType = bridge.value(QStringLiteral("type")).toString();
        data.L = presetNumberText(bridge.value(QStringLiteral("L")));
        data.b = presetNumberText(bridge.value(QStringLiteral("b")));
        data.h = presetNumberText(bridge.value(QStringLiteral("h")));
        data.E = presetNumberText(bridge.value(QStringLiteral("E")));
        data.nu = presetNumberText(bridge.value(QStringLiteral("nu")));

        const QJsonArray cases = raw.value(QStringLiteral("cases")).toArray();
        for (const QJsonValue &v : cases)
        {
            const QJsonObject obj = v.toObject();
            BeamCaseForm c;
            c.id = obj.value(QStringLiteral("id")).toString();
            c.name = obj.value(QStringLiteral("name")).toString();
            c.kind = obj.value(QStringLiteral("kind")).toString();
            c.q = presetNumberText(obj.value(QStringLiteral("q")));
            c.P = presetNumberText(obj.value(QStringLiteral("P")));
            c.x = presetNumberText(obj.value(QStringLiteral("x")));
            data.cases.append(c);
        }

        const QJsonObject solver = raw.value(QStringLiteral("solver")).toObject();
        if (solver.contains(QStringLiteral("method")))
            data.method = solver.value(QStringLiteral("method")).toString();
        data.nPoints = presetNumberText(solver.value(QStringLiteral("n_points")));
        return data;
    }
}

bool BeamReqBuilder::loadPresets(const QString &workDir, QList<BeamPreset> *presets, QString *error, int timeoutMs)
{
    if (presets)
        presets->clear();
    const QString absWorkDir = QDir(workDir).absolutePath();
    const QString reqCli = QDir(absWorkDir).absoluteFilePath(QStringLiteral("ui_params/req_cli.py"));
    if (!QFileInfo::exists(reqCli))
    {
        if (error)
            *error = QStringLiteral("找不到 ui_params/req_cli.py（工作目录: %1）").arg(absWorkDir);
        return false;
    }

    QProcess proc;
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.remove(QStringLiteral("PYTHONHOME"));   // 内嵌 Python37 的 HOME，不能传给外部 Python 3.x
    env.remove(QStringLiteral("PYTHONPATH"));
    env.insert(QStringLiteral("PYTHONIOENCODING"), QStringLiteral("utf-8"));
    env.insert(QStringLiteral("PYTHONUTF8"), QStringLiteral("1"));
    proc.setProcessEnvironment(env);
    proc.setWorkingDirectory(absWorkDir);
    proc.setProcessChannelMode(QProcess::SeparateChannels);
    proc.start(BeamSolverDriver::pythonExecutable(),
               QStringList() << QStringLiteral("ui_params/req_cli.py") << QStringLiteral("--form-spec"));
    if (!proc.waitForStarted(15000))
    {
        if (error)
            *error = QStringLiteral("无法启动 Python 进程：%1").arg(proc.errorString());
        return false;
    }
    if (!proc.waitForFinished(timeoutMs > 0 ? timeoutMs : 30000))
    {
        proc.kill();
        proc.waitForFinished(3000);
        if (error)
            *error = QStringLiteral("读取 --form-spec 超时（%1 ms）").arg(timeoutMs);
        return false;
    }
    const QByteArray out = proc.readAllStandardOutput();
    const QString errText = QString::fromUtf8(proc.readAllStandardError()).trimmed();
    if (proc.exitStatus() != QProcess::NormalExit || proc.exitCode() != 0)
    {
        if (error)
            *error = errText.isEmpty() ? QStringLiteral("--form-spec 退出码 %1").arg(proc.exitCode()) : errText;
        return false;
    }
    const QJsonDocument doc = QJsonDocument::fromJson(out);
    if (!doc.isObject())
    {
        if (error)
            *error = QStringLiteral("--form-spec 输出不是 JSON 对象");
        return false;
    }
    const QJsonObject presetsObj = doc.object().value(QStringLiteral("presets")).toObject();
    if (presetsObj.isEmpty())
    {
        if (error)
            *error = QStringLiteral("--form-spec 输出缺少 presets");
        return false;
    }
    for (auto it = presetsObj.constBegin(); it != presetsObj.constEnd(); ++it)
    {
        const QJsonObject item = it.value().toObject();
        const QJsonObject raw = item.value(QStringLiteral("raw")).toObject();
        if (raw.isEmpty())
            continue;
        BeamPreset preset;
        preset.key = it.key();
        preset.title = item.value(QStringLiteral("title")).toString();
        preset.raw = raw;
        preset.form = formFromPresetRaw(raw);
        if (presets)
            presets->append(preset);
    }
    if (presets && presets->isEmpty())
    {
        if (error)
            *error = QStringLiteral("--form-spec 的 presets 均缺少 raw");
        return false;
    }
    return true;
}
