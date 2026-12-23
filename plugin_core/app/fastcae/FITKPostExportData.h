#ifndef FITK_POST_EXPORT_DATA_H
#define FITK_POST_EXPORT_DATA_H

#include <QJsonObject>
#include <QJsonValue>
#include <QList>
#include <QString>
#include <QStringList>
#include <QVector>

namespace PostExport
{
    /**
     * @brief 极值信息（字段与 docs/data_contract.md v1.0 的 extrema 一致，单位 N·m / N / m / Pa）
     */
    struct Extrema
    {
        double M_max = 0.0;
        double M_max_x = 0.0;
        double M_min = 0.0;
        double M_min_x = 0.0;
        double V_max = 0.0;
        double V_max_x = 0.0;      ///< 采样点位置（契约 extrema 未给出，按采样点推导）
        double V_min = 0.0;
        double V_min_x = 0.0;
        double w_max = 0.0;
        double w_max_x = 0.0;
        double sigma_max = 0.0;
        double sigma_max_x = 0.0;  ///< 采样点位置（|sigma| 最大处，多处取最靠左）
    };

    /**
     * @brief 单个成功工况的曲线数据
     */
    struct CaseData
    {
        QString caseId;
        QVector<double> x;
        QVector<double> M;
        QVector<double> V;
        QVector<double> w;
        QVector<double> sigma;
        Extrema extrema;
        QJsonObject meta;

        int nPoints() const { return x.size(); }
        bool hasNegativeMoment() const;
        const QVector<double> *series(const QString &key) const;
    };

    /**
     * @brief 整份 res.json 的读取结果（与 Python 版 post_export/results.py 行为保持一致）
     */
    struct LoadOutcome
    {
        bool ok = false;            ///< 顶层结构可读（单工况失败不影响该值）
        QJsonObject bridge;
        QList<CaseData> cases;      ///< 成功工况
        QStringList errors;         ///< 全局错误（中文，对应 PostExportError.message）
        QStringList warnings;       ///< 单工况失败/跳过等中文警告
        int totalCases = 0;

        int skippedCases() const { return totalCases > cases.size() ? totalCases - cases.size() : 0; }
    };

    /**
     * @brief res.json 读取与校验器（只依赖 QtCore，错误信息为中文，不抛出异常）
     */
    class ResultLoader
    {
    public:
        static LoadOutcome loadFile(const QString &resPath);
        static QString formatSci(double value, int digits = 3);

    private:
        static QString formatErrorObj(const QJsonValue &error);
        static Extrema deriveExtrema(const CaseData &data);
        static QString caseLabel(const QString &caseId, const QString &detail);
        static bool parseCase(const QJsonValue &raw, int index, CaseData &out, QStringList &warnings);
    };
}

#endif // FITK_POST_EXPORT_DATA_H
