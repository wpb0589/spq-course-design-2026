#include "BeamFlowSupport.h"

#include <QDir>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonValue>
#include <QRegularExpression>

namespace BeamFlow
{
    QString absInWorkDir(const QString &workDir, const QString &path)
    {
        if (path.isEmpty())
            return QString();
        if (QDir::isAbsolutePath(path))
            return QDir::cleanPath(path);
        return QDir(workDir).absoluteFilePath(path);
    }

    QString errorCodeHint(const QString &code)
    {
        if (code == QLatin1String("E_INVALID_JSON"))
            return QStringLiteral("请求/结果文件不是合法 JSON 对象，请在页面①重新校验生成 req.json 后重试");
        if (code == QLatin1String("E_MISSING_FIELD"))
            return QStringLiteral("缺少必填字段，请对照页面①的字段规则补齐后重新校验");
        if (code == QLatin1String("E_INVALID_VALUE"))
            return QStringLiteral("字段取值不符合约束（如 L/b/h/E≤0、nu 越界、q/P≤0、id 重复或非法），请按页面①规则修正");
        if (code == QLatin1String("E_INVALID_LOAD_X"))
            return QStringLiteral("集中力位置须满足 0 ≤ x ≤ L，请修正集中力荷载的 x");
        if (code == QLatin1String("E_UNSUPPORTED_TYPE"))
            return QStringLiteral("连续梁为 v1.1 预留，请选择简支梁或悬臂梁");
        if (code == QLatin1String("E_SOLVER_ERROR"))
            return QStringLiteral("求解器内部错误，请查看日志中 solve.py 的错误输出");
        if (code == QLatin1String("E_WRITE_FAILED"))
            return QStringLiteral("结果或后处理文件写出失败，请检查输出路径是否存在且目录可写");
        return QString();
    }

    QStringList errorCodesInText(const QString &text)
    {
        QStringList codes;
        static const QRegularExpression re(QStringLiteral("\\[(E_[A-Z_]+)\\]"));
        auto it = re.globalMatch(text);
        while (it.hasNext())
        {
            const QString code = it.next().captured(1);
            if (!code.isEmpty() && !codes.contains(code))
                codes.append(code);
        }
        return codes;
    }

    QStringList errorCodesInRes(const QJsonObject &res)
    {
        QStringList codes;
        auto add = [&codes](const QString &code)
        {
            if (!code.isEmpty() && !codes.contains(code))
                codes.append(code);
        };
        add(res.value(QStringLiteral("error")).toObject().value(QStringLiteral("code")).toString());
        const QJsonArray results = res.value(QStringLiteral("results")).toArray();
        for (const QJsonValue &v : results)
        {
            const QJsonObject r = v.toObject();
            if (!r.value(QStringLiteral("ok")).toBool(false))
                add(r.value(QStringLiteral("error")).toObject().value(QStringLiteral("code")).toString());
        }
        return codes;
    }

    QString formatErrorHints(const QStringList &codes)
    {
        QStringList hints;
        for (const QString &code : codes)
        {
            const QString hint = errorCodeHint(code);
            if (!hint.isEmpty())
                hints << QStringLiteral("[%1] %2").arg(code, hint);
        }
        if (hints.isEmpty())
            return QString();
        return QStringLiteral("处理建议：%1").arg(hints.join(QStringLiteral("；")));
    }

    QString postExportFailureHint(const QString &absOutDir)
    {
        const QFileInfo outInfo(absOutDir);
        if (outInfo.exists() && !outInfo.isDir())
        {
            return QStringLiteral("处理建议：输出目录 %1 已是已存在文件，请改为不存在的目录或可写目录后重试")
                .arg(QDir::toNativeSeparators(absOutDir));
        }
        return QStringLiteral("处理建议：请检查后处理输出目录 %1 是否可创建/可写，并查看 post_export 日志后重试")
            .arg(QDir::toNativeSeparators(absOutDir));
    }
}
