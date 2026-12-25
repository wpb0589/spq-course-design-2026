#include "FITKPostExportData.h"

#include <QFile>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonParseError>
#include <QJsonValue>
#include <QPair>
#include <algorithm>
#include <cmath>

namespace PostExport
{
    namespace
    {
        const char *const kArrayFields[] = { "x", "M", "V", "w", "sigma" };

        bool isFiniteNumber(const QJsonValue &value, double &out)
        {
            if (!value.isDouble())
                return false;
            const double number = value.toDouble();
            if (!std::isfinite(number))
                return false;
            out = number;
            return true;
        }

        bool isFiniteNumber(const QJsonValue &value)
        {
            double dummy = 0.0;
            return isFiniteNumber(value, dummy);
        }

        bool isValidCaseId(const QString &caseId)
        {
            if (caseId.isEmpty() || caseId.size() > 16)
                return false;
            for (const QChar &ch : caseId)
            {
                const ushort code = ch.unicode();
                const bool valid = (code >= 'A' && code <= 'Z') || (code >= 'a' && code <= 'z')
                    || (code >= '0' && code <= '9') || code == '_' || code == '-';
                if (!valid)
                    return false;
            }
            return true;
        }
    }

    bool CaseData::hasNegativeMoment() const
    {
        const double scale = qMax(1.0, std::fabs(extrema.M_max));
        return extrema.M_min < -1e-9 * scale;
    }

    bool CaseData::isCombined() const
    {
        return meta.value(QStringLiteral("combined")).toBool(false);
    }

    const QVector<double> *CaseData::series(const QString &key) const
    {
        if (key == QLatin1String("x")) return &x;
        if (key == QLatin1String("M")) return &M;
        if (key == QLatin1String("V")) return &V;
        if (key == QLatin1String("w")) return &w;
        if (key == QLatin1String("sigma")) return &sigma;
        return nullptr;
    }

    bool CaseData::curveData(const QString &key, QVector<double> *xs, QVector<double> *ys) const
    {
        if (xs == nullptr || ys == nullptr)
            return false;
        const QVector<double> *series = this->series(key);
        if (series == nullptr || series->size() != x.size())
            return false;
        xs->clear();
        ys->clear();
        if (plotPoints.isEmpty())
        {
            *xs = x;
            *ys = *series;
            return xs->size() >= 2;
        }

        // 单条曲线值：按 key 从关键点取对应字段
        auto pointValue = [key](const PlotPoint &p) -> double
        {
            if (key == QLatin1String("M")) return p.M;
            if (key == QLatin1String("V")) return p.V;
            if (key == QLatin1String("w")) return p.w;
            if (key == QLatin1String("sigma")) return p.sigma;
            return p.x;
        };
        double maxAbsX = 0.0;
        for (double xv : x)
            maxAbsX = qMax(maxAbsX, std::fabs(xv));
        for (const PlotPoint &p : plotPoints)
            maxAbsX = qMax(maxAbsX, std::fabs(p.x));
        const double tol = 1e-9 * qMax(1.0, maxAbsX);

        QVector<QPair<double, double> > pairs;
        pairs.reserve(x.size() + plotPoints.size());
        for (int i = 0; i < x.size(); ++i)
        {
            bool replaced = false;
            for (const PlotPoint &p : plotPoints)
            {
                if (std::fabs(x.at(i) - p.x) <= tol)
                {
                    replaced = true;
                    break;
                }
            }
            if (!replaced)
                pairs.append(qMakePair(x.at(i), series->at(i)));
        }
        for (const PlotPoint &p : plotPoints)
            pairs.append(qMakePair(p.x, pointValue(p)));
        std::stable_sort(pairs.begin(), pairs.end(),
                         [](const QPair<double, double> &a, const QPair<double, double> &b)
                         {
                             return a.first < b.first;
                         });
        xs->reserve(pairs.size());
        ys->reserve(pairs.size());
        for (const auto &pair : pairs)
        {
            xs->append(pair.first);
            ys->append(pair.second);
        }
        return xs->size() >= 2;
    }

    QString ResultLoader::formatSci(double value, int digits)
    {
        if (value == 0.0)
            return QStringLiteral("0");
        if (!std::isfinite(value))
            return QString::number(value);
        // 工程记数口径（与 post_export/svg_plot.py 的 fmt_engineering 一致）：
        // 0.01 <= |v| < 1e6 用定点小数；|v| < 1e-6 视为计算尘埃按 0；其余用大写 E 科学计数法（无 + 号、不补零指数）：
        // 9.1E6、2.8437E7、8.06E-7、-1.667E-9 → 0
        const double magnitude = std::fabs(value);
        if (magnitude < 1e-6)
            return QStringLiteral("0");
        if (magnitude >= 1e-2 && magnitude < 1e6)
        {
            const int maxFrac = digits > 0 ? digits : 3;
            QString fixed = QString::number(value, 'f', maxFrac);
            while (fixed.contains(QLatin1Char('.')) && (fixed.endsWith(QLatin1Char('0')) || fixed.endsWith(QLatin1Char('.'))))
                fixed.chop(1);
            if (fixed.endsWith(QLatin1Char('.')))
                fixed.chop(1);
            return fixed == QStringLiteral("-0") ? QStringLiteral("0") : fixed;
        }
        // 科学计数法：至少保留 3 位有效数字（0.1% 分辨率），不因数字末尾恰好是 0 而少给精度：
        // 15625000 → 1.5625E7（而非 1.562E7）、9100000 → 9.1E6、1000000 → 1E6
        // 统一给到 6 位小数再裁剪尾随 0：15625000 → 1.5625E7、28437500 → 2.84375E7，
        // 不会因默认 digits=3 把 1.5625 截成 1.562
        int maxDecimals = digits > 0 ? qMax(digits, 6) : 6;
        QString sci = QString::number(value, 'e', maxDecimals);
        const int ePos = sci.indexOf(QLatin1Char('e'));
        if (ePos < 0)
            return sci;
        QString mant = sci.left(ePos);
        if (mant.contains(QLatin1Char('.')))
        {
            while (mant.endsWith(QLatin1Char('0')))
                mant.chop(1);
            if (mant.endsWith(QLatin1Char('.')))
                mant.chop(1);
        }
        bool ok = false;
        const int expv = sci.mid(ePos + 1).toInt(&ok);
        if (!ok)
            return sci;
        return mant + QLatin1Char('E') + QString::number(expv);
    }

    QString ResultLoader::formatErrorObj(const QJsonValue &error)
    {
        if (error.isObject())
        {
            const QJsonObject obj = error.toObject();
            QString code = obj.value(QStringLiteral("code")).toString();
            if (code.isEmpty())
                code = QStringLiteral("E_UNKNOWN");
            const QString message = obj.value(QStringLiteral("message")).toString().trimmed();
            if (!message.isEmpty())
                return QStringLiteral("错误码 %1：%2").arg(code, message);
            return QStringLiteral("错误码 %1").arg(code);
        }
        if (error.isString() && !error.toString().trimmed().isEmpty())
            return error.toString().trimmed();
        return QStringLiteral("未提供错误详情");
    }

    QString ResultLoader::caseLabel(const QString &caseId, const QString &detail)
    {
        return QStringLiteral("工况 %1 %2").arg(caseId, detail);
    }

    Extrema ResultLoader::deriveExtrema(const CaseData &data)
    {
        Extrema ext;
        const int n = data.x.size();
        if (n <= 0)
            return ext;

        int iMMax = 0, iMMin = 0, iVMax = 0, iVMin = 0, iWMax = 0, iSMax = 0;
        for (int i = 1; i < n; ++i)
        {
            if (data.M[i] > data.M[iMMax]) iMMax = i;
            if (data.M[i] < data.M[iMMin]) iMMin = i;
            if (data.V[i] > data.V[iVMax]) iVMax = i;
            if (data.V[i] < data.V[iVMin]) iVMin = i;
            if (data.w[i] > data.w[iWMax]) iWMax = i;
            if (std::fabs(data.sigma[i]) > std::fabs(data.sigma[iSMax])) iSMax = i;
        }

        ext.M_max = data.M[iMMax];
        ext.M_max_x = data.x[iMMax];
        ext.M_min = data.M[iMMin];
        ext.M_min_x = data.x[iMMin];
        ext.V_max = data.V[iVMax];
        ext.V_max_x = data.x[iVMax];
        ext.V_min = data.V[iVMin];
        ext.V_min_x = data.x[iVMin];
        ext.w_max = data.w[iWMax];
        ext.w_max_x = data.x[iWMax];
        ext.sigma_max = std::fabs(data.sigma[iSMax]);
        ext.sigma_max_x = data.x[iSMax];
        return ext;
    }

    bool ResultLoader::parseCase(const QJsonValue &raw, int index, CaseData &out, QStringList &warnings)
    {
        const QString indexLabel = QStringLiteral("第 %1 个工况").arg(index + 1);
        if (!raw.isObject())
        {
            warnings.append(QStringLiteral("%1格式错误：应为 JSON 对象，已跳过。").arg(indexLabel));
            return false;
        }

        const QJsonObject obj = raw.toObject();
        const QJsonValue caseIdValue = obj.value(QStringLiteral("case_id"));
        if (!caseIdValue.isString() || !isValidCaseId(caseIdValue.toString()))
        {
            warnings.append(QStringLiteral("%1的 case_id 不合法或缺失（须为 1~16 位字母/数字/下划线/短横线），已跳过。")
                                .arg(indexLabel));
            return false;
        }
        const QString caseId = caseIdValue.toString();

        // 单工况 ok 必须是布尔值；false 只跳过该工况，其余工况继续
        if (!obj.contains(QStringLiteral("ok")))
        {
            warnings.append(QStringLiteral("工况 %1 缺少字段 ok，无法确认计算状态，已跳过。其余工况继续处理。")
                                .arg(caseId));
            return false;
        }
        const QJsonValue caseOk = obj.value(QStringLiteral("ok"));
        if (!caseOk.isBool())
        {
            warnings.append(QStringLiteral("工况 %1 的字段 ok 必须为布尔值 true 或 false，无法确认计算状态，已跳过。其余工况继续处理。")
                                .arg(caseId));
            return false;
        }
        if (!caseOk.toBool())
        {
            warnings.append(
                QStringLiteral("工况 %1 计算失败，已跳过（%2）。其余工况继续处理。")
                    .arg(caseId, formatErrorObj(obj.value(QStringLiteral("error")))));
            return false;
        }

        // 1) 必填数组字段是否存在
        QStringList missingFields;
        for (const char *field : kArrayFields)
        {
            const QString name = QString::fromLatin1(field);
            if (!obj.contains(name))
                missingFields.append(name);
        }
        if (!missingFields.isEmpty())
        {
            warnings.append(caseLabel(caseId, QStringLiteral("缺少字段：%1，无法绘图或导出 CSV，已跳过。")
                                                   .arg(missingFields.join(QStringLiteral("、")))));
            return false;
        }

        // 2) 类型、数值有效性、长度
        CaseData data;
        data.caseId = caseId;
        QVector<double> *targets[] = { &data.x, &data.M, &data.V, &data.w, &data.sigma };
        for (int f = 0; f < 5; ++f)
        {
            const QString name = QString::fromLatin1(kArrayFields[f]);
            const QJsonValue value = obj.value(name);
            if (!value.isArray())
            {
                warnings.append(caseLabel(caseId, QStringLiteral("的字段 %1 应为数值数组，实际类型错误，已跳过。").arg(name)));
                return false;
            }
            const QJsonArray array = value.toArray();
            if (array.size() < 2)
            {
                warnings.append(caseLabel(caseId, QStringLiteral("的字段 %1 只有 %2 个采样点，至少需要 2 个才能绘制曲线，已跳过。")
                                                       .arg(name).arg(array.size())));
                return false;
            }
            QVector<double> &target = *targets[f];
            target.reserve(array.size());
            for (int i = 0; i < array.size(); ++i)
            {
                double number = 0.0;
                if (!isFiniteNumber(array.at(i), number))
                {
                    warnings.append(caseLabel(caseId, QStringLiteral("的字段 %1 第 %2 个元素不是有效数值，已跳过。")
                                                           .arg(name).arg(i + 1)));
                    return false;
                }
                target.append(number);
            }
        }

        // 3) 数组长度必须一致
        const int expectedLength = data.x.size();
        if (data.M.size() != expectedLength || data.V.size() != expectedLength
            || data.w.size() != expectedLength || data.sigma.size() != expectedLength)
        {
            warnings.append(caseLabel(caseId, QStringLiteral("数组长度不一致（x=%1，M=%2，V=%3，w=%4，sigma=%5），无法绘图或导出 CSV，已跳过。")
                                                   .arg(data.x.size()).arg(data.M.size()).arg(data.V.size())
                                                   .arg(data.w.size()).arg(data.sigma.size())));
            return false;
        }

        // 4) x 必须严格递增
        for (int i = 0; i + 1 < data.x.size(); ++i)
        {
            if (data.x[i] >= data.x[i + 1])
            {
                warnings.append(caseLabel(caseId, QStringLiteral("的 x 坐标未按严格递增顺序排列，已跳过。")));
                return false;
            }
        }

        // 5) extrema：优先用契约精确值，缺失/非法字段按采样点兜底
        const Extrema derived = deriveExtrema(data);
        data.extrema = derived;
        data.extrema.sigma_max_x_from_res = false;
        const QStringList extremaKeys = {
            QStringLiteral("M_max"), QStringLiteral("M_max_x"), QStringLiteral("M_min"), QStringLiteral("M_min_x"),
            QStringLiteral("V_max"), QStringLiteral("V_min"), QStringLiteral("w_max"), QStringLiteral("w_max_x"),
            QStringLiteral("sigma_max")
        };
        const QJsonValue rawExtrema = obj.value(QStringLiteral("extrema"));
        if (rawExtrema.isObject())
        {
            const QJsonObject extObj = rawExtrema.toObject();
            QStringList missingExtrema;
            double value = 0.0;
            for (const QString &key : extremaKeys)
            {
                if (isFiniteNumber(extObj.value(key), value))
                {
                    if (key == QLatin1String("M_max")) data.extrema.M_max = value;
                    else if (key == QLatin1String("M_max_x")) data.extrema.M_max_x = value;
                    else if (key == QLatin1String("M_min")) data.extrema.M_min = value;
                    else if (key == QLatin1String("M_min_x")) data.extrema.M_min_x = value;
                    else if (key == QLatin1String("V_max")) data.extrema.V_max = value;
                    else if (key == QLatin1String("V_min")) data.extrema.V_min = value;
                    else if (key == QLatin1String("w_max")) data.extrema.w_max = value;
                    else if (key == QLatin1String("w_max_x")) data.extrema.w_max_x = value;
                    else if (key == QLatin1String("sigma_max")) data.extrema.sigma_max = value;
                }
                else
                {
                    missingExtrema.append(key);
                }
            }
            if (isFiniteNumber(extObj.value(QStringLiteral("sigma_max_x")), value))
            {
                data.extrema.sigma_max_x = value;
                data.extrema.sigma_max_x_from_res = true;
            }
            if (isFiniteNumber(extObj.value(QStringLiteral("V_max_x")), value))
                data.extrema.V_max_x = value;
            if (isFiniteNumber(extObj.value(QStringLiteral("V_min_x")), value))
                data.extrema.V_min_x = value;
            if (!missingExtrema.isEmpty())
            {
                warnings.append(QStringLiteral("工况 %1：extrema 缺少或包含非法字段（%2），已按采样点重新计算。")
                                    .arg(caseId, missingExtrema.join(QStringLiteral("、"))));
            }
        }
        else
        {
            warnings.append(QStringLiteral("工况 %1：缺少 extrema 字段，已按采样点重新计算极值。").arg(caseId));
        }

        data.meta = obj.value(QStringLiteral("meta")).toObject();

        // 6) 可选绘图关键点 meta.plot_points（集中力突变两侧 / 采样网格外极值点）：
        //    格式非法或缺失时静默忽略（向后兼容旧 res.json），不影响原采样数据与 CSV 导出
        const QJsonValue rawPlotPoints = data.meta.value(QStringLiteral("plot_points"));
        if (rawPlotPoints.isArray())
        {
            const QJsonArray ppArray = rawPlotPoints.toArray();
            for (const QJsonValue &ppVal : ppArray)
            {
                if (!ppVal.isObject())
                    continue;
                const QJsonObject ppObj = ppVal.toObject();
                PlotPoint p;
                if (isFiniteNumber(ppObj.value(QStringLiteral("x")), p.x)
                    && isFiniteNumber(ppObj.value(QStringLiteral("M")), p.M)
                    && isFiniteNumber(ppObj.value(QStringLiteral("V")), p.V)
                    && isFiniteNumber(ppObj.value(QStringLiteral("w")), p.w)
                    && isFiniteNumber(ppObj.value(QStringLiteral("sigma")), p.sigma))
                {
                    data.plotPoints.append(p);
                }
            }
        }
        out = data;
        return true;
    }

    LoadOutcome ResultLoader::loadFile(const QString &resPath)
    {
        LoadOutcome outcome;

        if (QFileInfo(resPath).isDir())
        {
            outcome.errors.append(QStringLiteral("结果文件路径指向的是文件夹而不是文件：%1。请指定 res.json 文件。").arg(resPath));
            return outcome;
        }

        QFile file(resPath);
        if (!file.exists())
        {
            outcome.errors.append(QStringLiteral("结果文件不存在：%1。请确认求解已完成，或检查结果文件路径是否正确。").arg(resPath));
            return outcome;
        }
        if (!file.open(QIODevice::ReadOnly))
        {
            outcome.errors.append(QStringLiteral("无法读取结果文件：%1（%2）。请检查文件权限或是否被其他程序占用。")
                                      .arg(resPath, file.errorString()));
            return outcome;
        }
        QByteArray raw = file.readAll();
        file.close();
        if (raw.startsWith("\xEF\xBB\xBF"))
            raw.remove(0, 3);

        QJsonParseError parseError;
        const QJsonDocument doc = QJsonDocument::fromJson(raw, &parseError);
        if (parseError.error != QJsonParseError::NoError)
        {
            const QByteArray prefix = raw.left(parseError.offset);
            const int line = prefix.count('\n') + 1;
            const int lastNewLine = prefix.lastIndexOf('\n');
            const int column = parseError.offset - lastNewLine;
            outcome.errors.append(
                QStringLiteral("结果文件 JSON 格式损坏，无法解析：%1（第 %2 行第 %3 列：%4）。"
                               "请重新运行求解，或检查文件是否写入完整。")
                    .arg(resPath).arg(line).arg(column).arg(parseError.errorString()));
            return outcome;
        }
        if (!doc.isObject())
        {
            outcome.errors.append(QStringLiteral("结果文件顶层应为 JSON 对象，无法读取。"));
            return outcome;
        }

        const QJsonObject root = doc.object();
        if (!root.contains(QStringLiteral("ok")))
        {
            outcome.errors.append(QStringLiteral("结果文件缺少顶层字段 ok，无法确认求解状态。请重新运行求解生成完整结果文件。"));
            return outcome;
        }
        const QJsonValue rootOk = root.value(QStringLiteral("ok"));
        if (!rootOk.isBool())
        {
            outcome.errors.append(
                QStringLiteral("结果文件顶层字段 ok 必须为布尔值 true 或 false，实际类型错误。"
                               "无法确认求解状态，请重新运行求解生成完整结果文件。"));
            return outcome;
        }
        if (!rootOk.toBool())
        {
            // 区分“全局错误”与“部分工况失败”：
            // - 全局错误：results 为空，或带顶层 error（solve.py 对整份请求失败即如此输出）；
            // - 部分工况失败：results 非空且至少有一条 ok=true、无顶层 error（solve.py 对单工况失败
            //   仍写顶层 ok=false，但其余工况继续求解并保留成功结果）。
            const QJsonValue topError = root.value(QStringLiteral("error"));
            bool hasTopError = false;
            if (topError.isObject())
                hasTopError = !topError.toObject().isEmpty();
            else if (topError.isString())
                hasTopError = !topError.toString().trimmed().isEmpty();
            else if (topError.isArray())
                hasTopError = !topError.toArray().isEmpty();
            else
                hasTopError = !topError.isUndefined() && !topError.isNull();
            int okCount = 0;
            const QJsonValue resultsValue = root.value(QStringLiteral("results"));
            if (resultsValue.isArray())
            {
                const QJsonArray arr = resultsValue.toArray();
                for (int i = 0; i < arr.size(); ++i)
                {
                    if (!arr.at(i).isObject())
                        continue;
                    const QJsonValue caseOk = arr.at(i).toObject().value(QStringLiteral("ok"));
                    if (caseOk.isBool() && caseOk.toBool())
                        ++okCount;
                }
            }
            if (okCount > 0 && !hasTopError)
            {
                outcome.warnings.append(
                    QStringLiteral("结果文件顶层 ok=false（存在失败工况），但包含 %1 个成功工况；"
                                   "按单工况失败处理，仅导出成功工况，其余工况继续处理。")
                        .arg(okCount));
            }
            else
            {
                outcome.errors.append(
                    QStringLiteral("结果文件标记求解失败（ok=false，%1）。请根据错误提示修正输入后重新求解。")
                        .arg(formatErrorObj(topError)));
                return outcome;
            }
        }
        if (!root.value(QStringLiteral("results")).isArray())
        {
            outcome.errors.append(QStringLiteral("结果文件缺少 results 数组（或类型错误），无法读取工况结果。"));
            return outcome;
        }

        outcome.bridge = root.value(QStringLiteral("bridge")).toObject();
        const QJsonArray results = root.value(QStringLiteral("results")).toArray();
        outcome.totalCases = results.size();
        if (results.isEmpty())
            outcome.warnings.append(QStringLiteral("结果文件 results 为空，没有可展示的工况。"));

        for (int i = 0; i < results.size(); ++i)
        {
            CaseData data;
            if (parseCase(results.at(i), i, data, outcome.warnings))
                outcome.cases.append(data);
        }
        if (outcome.cases.isEmpty())
            outcome.warnings.append(QStringLiteral("结果文件中没有可用的工况数据，未生成图表与 CSV。"));

        outcome.ok = true;
        return outcome;
    }
}
