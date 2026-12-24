#ifndef FITK_POST_EXPORT_WIDGET_H
#define FITK_POST_EXPORT_WIDGET_H

#include "FITKPostExportData.h"

#include <QColor>
#include <QStringList>
#include <QWidget>

class QComboBox;
class QLabel;
class QPushButton;
class QTableWidget;

namespace Plot
{
    class FITKXYPlotWindow;
    class FITKXYCurveDrawProp;
}

namespace PostExport
{
    /**
     * @brief FastCAE 结果后处理控件（王嘉程）
     *
     * 使用 FITKPlotWindow 组件（FITKXYPlotWindow + FITKXYCurveDrawManager）绘制
     * M(x) / V(x) / w(x) / sigma(x) 曲线，并用单点曲线在图上标注极值；
     * 顶部摘要表显示 M_max、M_min、w_max、sigma_max 及其位置；
     * 支持把当前工况导出为 CSV（列 x,M,V,w,sigma）。
     *
     * 异常处理：结果文件缺失、JSON 损坏、ok=false、数组长度不一致等情况
     * 通过中文提示写入 FITKMessage（FITKCompMessageWidget 控制台）+ 控件内提示条，
     * 不抛异常、不崩溃。
     */
    class FITKPostExportWidget : public QWidget
    {
        Q_OBJECT
    public:
        explicit FITKPostExportWidget(QWidget *parent = nullptr);
        ~FITKPostExportWidget() override;

        /**
         * @brief 加载并展示 res.json。成功返回 true；任何异常均给出中文提示并返回 false。
         */
        bool loadResult(const QString &resPath);

        /**
         * @brief 清空当前工况、曲线与提示信息。
         */
        void clearAll();

        /**
         * @brief 把当前工况导出为 CSV（列 x,M,V,w,sigma），失败时给出中文提示并返回 false。
         */
        bool exportCurrentCsv(const QString &csvPath);

        bool hasData() const { return _hasData; }
        QString currentCaseId() const;
        /** 切换当前工况（按 case_id）；不存在返回 false。重载结果后用于保持原选中工况。 */
        bool selectCase(const QString &caseId);
        /** 切换当前曲线字段（M / V / w / sigma），找不到返回 false。 */
        bool selectCurve(const QString &key);
        QStringList messageLog() const { return _messages; }

    signals:
        void csvExported(const QString &csvPath);

    private slots:
        void onCaseChanged(int index);
        void onCurveChanged(int index);
        void onExportCsvClicked();

    private:
        void refreshCurrentCase();
        void updateSummaryTable();
        void updatePlot();
        void showMessage(bool isError, const QString &message);
        void addAnnotation(double x, double y, const QString &label, const QColor &color);

        QComboBox *_caseSelector = nullptr;
        QComboBox *_curveSelector = nullptr;
        QPushButton *_exportButton = nullptr;
        QTableWidget *_summaryTable = nullptr;
        QLabel *_messageLabel = nullptr;
        Plot::FITKXYPlotWindow *_plotWindow = nullptr;

        LoadOutcome _outcome;
        QList<CaseData> _cases;
        QStringList _messages;
        int _currentCase = -1;
        bool _hasData = false;
    };
}

#endif // FITK_POST_EXPORT_WIDGET_H
