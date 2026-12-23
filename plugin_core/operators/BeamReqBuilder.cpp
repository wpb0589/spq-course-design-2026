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

    QJsonArray combinations;
    for (const BeamCombinationForm &cb : data.combinations)
    {
        QJsonObject obj;
        obj.insert(QStringLiteral("id"), cb.id.trimmed());
        if (!cb.name.trimmed().isEmpty())
            obj.insert(QStringLiteral("name"), cb.name.trimmed());
        obj.insert(QStringLiteral("expr"), cb.expr.trimmed());
        combinations.append(obj);
    }

    QJsonObject raw;
    raw.insert(QStringLiteral("bridge"), bridge);
    raw.insert(QStringLiteral("cases"), cases);
    if (!combinations.isEmpty())
        raw.insert(QStringLiteral("combinations"), combinations);
    raw.insert(QStringLiteral("solver"), solver);
    return raw;
}

namespace
{
    // 把 JSON 数值/数字字符串统一转成表单字符串；失败返回 false
    bool jsonValueToFormString(const QJsonValue &v, QString *out)
    {
        if (v.isDouble())
        {
            const double d = v.toDouble();
            if (!std::isfinite(d))
                return false;
            *out = QString::number(d, 'g', 15);
            return true;
        }
        if (v.isString())
        {
            const QString s = v.toString().trimmed();
            if (s.isEmpty())
                return false;
            *out = s;
            return true;
        }
        return false;
    }

    bool formNumberValid(const QString &text, double *value = nullptr)
    {
        bool ok = false;
        const double d = text.trimmed().toDouble(&ok);
        if (!ok || !std::isfinite(d))
            return false;
        if (value)
            *value = d;
        return true;
    }
}

bool BeamReqBuilder::fromModelJson(const QJsonObject &obj, const BeamFormData &fallback, BeamFormData *out,
                                   QString *modelName, QString *error)
{
    if (out == nullptr)
        return false;
    *out = fallback;
    if (error)
        error->clear();

    // 模型对象：优先 model / bridge / geometry，否则把顶层当作模型对象
    QJsonObject model;
    if (obj.value(QStringLiteral("model")).isObject())
        model = obj.value(QStringLiteral("model")).toObject();
    else if (obj.value(QStringLiteral("bridge")).isObject())
        model = obj.value(QStringLiteral("bridge")).toObject();
    else if (obj.value(QStringLiteral("geometry")).isObject())
        model = obj.value(QStringLiteral("geometry")).toObject();
    else
        model = obj;

    const bool hasGeom = model.contains(QStringLiteral("type")) || model.contains(QStringLiteral("L"))
        || model.contains(QStringLiteral("b")) || model.contains(QStringLiteral("h")) || model.contains(QStringLiteral("E"));
    if (!hasGeom)
    {
        if (error)
            *error = QStringLiteral("不是有效的梁桥模型文件：缺少 model/bridge 对象（需包含 type、L、b、h、E）");
        return false;
    }

    const QString type = model.value(QStringLiteral("type")).toString().trimmed();
    if (type.isEmpty())
    {
        if (error)
            *error = QStringLiteral("模型文件缺少桥型字段 type（simply_supported / cantilever）");
        return false;
    }
    if (type != QStringLiteral("simply_supported") && type != QStringLiteral("cantilever"))
    {
        if (error)
            *error = QStringLiteral("不支持的桥型 type=%1（当前仅支持 simply_supported / cantilever）").arg(type);
        return false;
    }

    QString Ls, bs, hs, Es, nus;
    const char *geomKeys[] = {"L", "b", "h", "E"};
    QString *geomOut[] = {&Ls, &bs, &hs, &Es};
    for (int i = 0; i < 4; ++i)
    {
        const QString key = QLatin1String(geomKeys[i]);
        if (!model.contains(key) || !jsonValueToFormString(model.value(key), geomOut[i]))
        {
            if (error)
                *error = QStringLiteral("模型文件字段 %1 缺失或不是有效数值").arg(key);
            return false;
        }
        double val = 0.0;
        if (!formNumberValid(*geomOut[i], &val) || val <= 0.0)
        {
            if (error)
                *error = QStringLiteral("模型文件字段 %1 必须为大于 0 的有限数值").arg(key);
            return false;
        }
    }
    if (model.contains(QStringLiteral("nu")))
    {
        double nuVal = 0.0;
        if (!jsonValueToFormString(model.value(QStringLiteral("nu")), &nus) || !formNumberValid(nus, &nuVal)
            || nuVal < 0.0 || nuVal >= 0.5)
        {
            if (error)
                *error = QStringLiteral("模型文件字段 nu 必须满足 0 <= nu < 0.5");
            return false;
        }
    }
    else
    {
        nus = fallback.nu;
    }

    out->bridgeType = type;
    out->L = Ls;
    out->b = bs;
    out->h = hs;
    out->E = Es;
    out->nu = nus;

    // 可选：cases（req.json / 带工况的模型文件）
    if (obj.value(QStringLiteral("cases")).isArray())
    {
        const QJsonArray cases = obj.value(QStringLiteral("cases")).toArray();
        if (!cases.isEmpty())
        {
            QList<BeamCaseForm> parsed;
            const double Lval = Ls.toDouble();
            for (int i = 0; i < cases.size(); ++i)
            {
                const QJsonObject c = cases.at(i).toObject();
                BeamCaseForm cf;
                cf.id = c.value(QStringLiteral("id")).toString().trimmed();
                cf.name = c.value(QStringLiteral("name")).toString().trimmed();
                cf.kind = c.value(QStringLiteral("kind")).toString().trimmed();
                if (cf.id.isEmpty() || (cf.kind != QStringLiteral("uniform") && cf.kind != QStringLiteral("point")))
                {
                    if (error)
                        *error = QStringLiteral("模型文件 cases[%1] 缺少 id 或 kind 非法（uniform / point）").arg(i);
                    return false;
                }
                if (cf.kind == QStringLiteral("uniform"))
                {
                    double qVal = 0.0;
                    if (!jsonValueToFormString(c.value(QStringLiteral("q")), &cf.q) || !formNumberValid(cf.q, &qVal) || qVal <= 0.0)
                    {
                        if (error)
                            *error = QStringLiteral("模型文件 cases[%1]（uniform）缺少有效 q 或 q <= 0").arg(i);
                        return false;
                    }
                }
                else
                {
                    double pVal = 0.0, xVal = 0.0;
                    if (!jsonValueToFormString(c.value(QStringLiteral("P")), &cf.P) || !formNumberValid(cf.P, &pVal) || pVal <= 0.0)
                    {
                        if (error)
                            *error = QStringLiteral("模型文件 cases[%1]（point）缺少有效 P 或 P <= 0").arg(i);
                        return false;
                    }
                    if (!jsonValueToFormString(c.value(QStringLiteral("x")), &cf.x) || !formNumberValid(cf.x, &xVal)
                        || xVal < 0.0 || xVal > Lval)
                    {
                        if (error)
                            *error = QStringLiteral("模型文件 cases[%1]（point）缺少有效 x 或 x 超出 [0, L]").arg(i);
                        return false;
                    }
                }
                parsed.append(cf);
            }
            out->cases = parsed;
        }
    }

    // 可选：荷载组合 combinations（req.json 形态为 terms 数组；也兼容 raw 表单的 expr 表达式）
    if (obj.contains(QStringLiteral("combinations")))
    {
        const QJsonValue combosVal = obj.value(QStringLiteral("combinations"));
        if (!combosVal.isArray())
        {
            if (error)
                *error = QStringLiteral("模型文件 combinations 必须为数组");
            return false;
        }
        QList<BeamCombinationForm> parsedCombos;
        const QJsonArray combos = combosVal.toArray();
        for (int i = 0; i < combos.size(); ++i)
        {
            if (!combos.at(i).isObject())
            {
                if (error)
                    *error = QStringLiteral("模型文件 combinations[%1] 必须为对象").arg(i);
                return false;
            }
            const QJsonObject c = combos.at(i).toObject();
            BeamCombinationForm cf;
            cf.id = c.value(QStringLiteral("id")).toString().trimmed();
            cf.name = c.value(QStringLiteral("name")).toString().trimmed();
            if (cf.id.isEmpty())
            {
                if (error)
                    *error = QStringLiteral("模型文件 combinations[%1] 缺少 id").arg(i);
                return false;
            }
            if (c.value(QStringLiteral("expr")).isString())
            {
                cf.expr = c.value(QStringLiteral("expr")).toString().trimmed();
            }
            else if (c.value(QStringLiteral("terms")).isArray())
            {
                const QJsonArray terms = c.value(QStringLiteral("terms")).toArray();
                QStringList parts;
                for (const QJsonValue &tv : terms)
                {
                    if (!tv.isObject())
                        continue;
                    const QJsonObject t = tv.toObject();
                    const QString ref = t.value(QStringLiteral("case")).toString().trimmed();
                    if (ref.isEmpty())
                        continue;
                    double factor = 1.0;
                    const QJsonValue fv = t.value(QStringLiteral("factor"));
                    if (fv.isDouble())
                        factor = fv.toDouble();
                    parts.append(QStringLiteral("%1*%2").arg(ref, QString::number(factor, 'g', 12)));
                }
                cf.expr = parts.join(QStringLiteral(" + "));
            }
            if (cf.expr.isEmpty())
            {
                if (error)
                    *error = QStringLiteral("模型文件 combinations[%1] 缺少叠加项（terms 或 expr）").arg(i);
                return false;
            }
            parsedCombos.append(cf);
        }
        out->combinations = parsedCombos;
    }

    // 可选：solver
    if (obj.value(QStringLiteral("solver")).isObject())
    {
        const QJsonObject solver = obj.value(QStringLiteral("solver")).toObject();
        if (solver.contains(QStringLiteral("method")))
        {
            const QString method = solver.value(QStringLiteral("method")).toString().trimmed();
            if (method != QStringLiteral("analytic") && method != QStringLiteral("beam_fem"))
            {
                if (error)
                    *error = QStringLiteral("模型文件 solver.method 仅支持 analytic / beam_fem");
                return false;
            }
            out->method = method;
        }
        if (solver.contains(QStringLiteral("n_points")))
        {
            const QJsonValue np = solver.value(QStringLiteral("n_points"));
            if (!np.isDouble())
            {
                if (error)
                    *error = QStringLiteral("模型文件 solver.n_points 必须为整数");
                return false;
            }
            const double npd = np.toDouble();
            const int npi = static_cast<int>(npd);
            if (static_cast<double>(npi) != npd || npi < 5 || npi > 10001)
            {
                if (error)
                    *error = QStringLiteral("模型文件 solver.n_points 必须为 5~10001 的整数");
                return false;
            }
            out->nPoints = QString::number(npi);
        }
    }

    if (modelName)
    {
        QString nm = obj.value(QStringLiteral("name")).toString().trimmed();
        if (nm.isEmpty())
            nm = model.value(QStringLiteral("name")).toString().trimmed();
        *modelName = nm;
    }
    return true;
}

bool BeamReqBuilder::loadModelFile(const QString &filePath, const BeamFormData &fallback, BeamFormData *out,
                                   QString *modelName, QString *error)
{
    if (error)
        error->clear();
    QFile f(filePath);
    if (!f.open(QIODevice::ReadOnly))
    {
        if (error)
            *error = QStringLiteral("无法打开模型文件：%1").arg(QDir::toNativeSeparators(filePath));
        return false;
    }
    const QByteArray bytes = f.readAll();
    f.close();
    QJsonParseError pe;
    const QJsonDocument doc = QJsonDocument::fromJson(bytes, &pe);
    if (pe.error != QJsonParseError::NoError || !doc.isObject())
    {
        if (error)
            *error = QStringLiteral("模型文件不是有效的 JSON 对象：%1").arg(pe.errorString());
        return false;
    }
    QString name;
    if (!fromModelJson(doc.object(), fallback, out, &name, error))
        return false;
    if (name.isEmpty())
        name = QFileInfo(filePath).completeBaseName();
    if (modelName)
        *modelName = name;
    return true;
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
