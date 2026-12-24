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
        double sigma_max_x = 0.0;  ///< 采样点位置（|sigma| 最大处，多处取最靠左；res.extrema 给出时以精确值为准）
        bool sigma_max_x_from_res = false; ///< sigma_max_x 是否来自 res.extrema 可选字段
    };

    /**
     * @brief 可选绘图关键点（res.json 中 results[].meta.plot_points 的一项）
     *
     * 求解器在集中力作用点给出左右两侧极限（V 突变）与采样网格外的极值点，
     * 用于曲线绘制时补入原等距采样曲线，使集中力处弯矩图呈尖角、极值标记落在曲线上。
     */
    struct PlotPoint
    {
        double x = 0.0;
        double M = 0.0;
        double V = 0.0;
        double w = 0.0;
        double sigma = 0.0;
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
        QVector<PlotPoint> plotPoints; ///< meta.plot_points（可选，空表示旧结果/无需补充）
        Extrema extrema;
        QJsonObject meta;

        int nPoints() const { return x.size(); }
        bool hasNegativeMoment() const;
        bool isCombined() const;
        const QVector<double> *series(const QString &key) const;
        /**
         * @brief 返回用于绘图的曲线 (x, y)：原采样点 + plot_points 关键点合并（同 x 保留突变两侧）
         * @return false 表示 key 非法或数据不足
         */
        bool curveData(const QString &key, QVector<double> *xs, QVector<double> *ys) const;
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
        /// 工程记数（与 formatSci 同口径）：0.01 ≤ |v| < 1e6 定点、|v| < 1e-6 视为 0、其余大写 E 科学计数法
        static QString formatEngineering(double value, int digits = 3) { return formatSci(value, digits); }

    private:
        static QString formatErrorObj(const QJsonValue &error);
        static Extrema deriveExtrema(const CaseData &data);
        static QString caseLabel(const QString &caseId, const QString &detail);
        static bool parseCase(const QJsonValue &raw, int index, CaseData &out, QStringList &warnings);
    };
}

#endif // FITK_POST_EXPORT_DATA_H
