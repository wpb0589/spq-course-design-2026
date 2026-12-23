#ifndef __BEAMBRIDGE_MAINWINDOW__
#define __BEAMBRIDGE_MAINWINDOW__

#include <QJsonObject>
#include <QMainWindow>
#include <QString>

#include "BeamReqBuilder.h"

class QComboBox;
class QLabel;
class QLineEdit;
class QPlainTextEdit;
class QPushButton;
namespace PostExport { class FITKPostExportWidget; }
class QTableWidget;
class QTabWidget;

/**
 * @brief AppBeamBridge 主窗口（D3 集成，Issue #6 / R-002）
 *
 * “参数与工况”页：原生 Qt 表单（字段与 ui_params/form_spec.py 对齐）→ 外部进程
 *   `python ui_params/req_cli.py --spec out/ui_form.json --out <req.json>` 校验并生成 req.json；
 * “运行主流程”：复用 BeamRunController 调用 solve.py → 读取 res.json；
 * “结果展示”页：极值表（含 req.json 的 id→name 映射）、M/V/w/sigma 曲线（FastCAE 原生
 *   FITKPlotWindow 绘图组件 PostExport::FITKPostExportWidget 展示）与“导出当前工况 CSV”按钮。
 * 本类作为业务面板由 BeamNativeMainWindow（GUI::MainWindow）嵌入左侧停靠区；
 * 无界面端到端回归仍由 CommandLineHandler（-nogui）提供，行为不变。
 */
class BeamBridgeMainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit BeamBridgeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                  QWidget *parent = nullptr);
    ~BeamBridgeMainWindow() override = default;

    /**
     * @brief 载入内置示例：0 = 简支梁全跨均布（V-001），1 = 悬臂梁自由端集中力（V-003）
     */
    void applyPreset(int index);

    /**
     * @brief 以当前表单执行“校验并生成 req.json”（buildOnly=true）或完整主流程
     */
    bool runCurrentForm(bool buildOnly);

    QJsonObject lastReq() const { return _lastReq; }
    QJsonObject lastRes() const { return _lastRes; }
    QString lastSummary() const { return _lastSummary; }
    QString currentResultCaseId() const;

    /**
     * @brief 无人工点击的 GUI 冒烟回归：依次载入两个示例、执行完整流程、保存截图与报告后退出
     * @return 全部成功返回 true
     */
    bool runUiSmoke(const QString &outDir);

private slots:
    void onAddCase();
    void onRemoveCase();
    void onValidateOnly();
    void onRunClicked();
    void onPresetSimplyUniform();
    void onPresetCantileverTip();
    void onResultCaseChanged(int index);
    void onCurveChanged(int index);
    void onExportCsv();
    void onBrowseReq();
    void onBrowseRes();
    void onBrowseOutDir();
    void onBridgeTypeChanged(int index);

private:
    BeamFormData collectForm() const;
    void setForm(const BeamFormData &data);
    void appendLog(const QString &text);
    bool runFlow(bool buildOnly);
    int runPostExport(const QString &resPath, const QString &outDir, const QString &caseFilter,
                      QString *stdoutText, QString *stderrText);
    void populateResultArea();
    void updateSvgPreview();
    QString caseName(const QString &caseId) const;
    QString absInWorkDir(const QString &path) const;
    const BeamPreset *presetByKey(const QString &key) const;

    QString _workDir;
    bool _silentMode = false;

    // 预设数据（来源 ui_params/presets.py，经 req_cli.py --form-spec 读取；失败时回退内置）
    QList<BeamPreset> _presets;
    bool _presetsFromSpec = false;

    QJsonObject _lastReq;
    QJsonObject _lastRes;
    QString _lastResRelPath;
    QString _lastOutRelDir;
    bool _lastRunOk = false;
    int _lastPostRc = -1;   ///< 最近一次完整流程 post_export 退出码（未执行为 -1）
    QString _lastSummary;

    // 参数与工况页
    QComboBox *_bridgeType = nullptr;
    QLabel *_bridgeHint = nullptr;
    QLineEdit *_LEdit = nullptr;
    QLineEdit *_bEdit = nullptr;
    QLineEdit *_hEdit = nullptr;
    QLineEdit *_EEdit = nullptr;
    QLineEdit *_nuEdit = nullptr;
    QTableWidget *_caseTable = nullptr;
    QComboBox *_methodCombo = nullptr;
    QLineEdit *_nPointsEdit = nullptr;
    QLineEdit *_reqEdit = nullptr;
    QLineEdit *_resEdit = nullptr;
    QLineEdit *_outDirEdit = nullptr;
    QPushButton *_validateButton = nullptr;
    QPushButton *_runButton = nullptr;

    // 结果展示页
    QTabWidget *_tabs = nullptr;
    QTableWidget *_extremaTable = nullptr;
    QComboBox *_resultCaseCombo = nullptr;
    QComboBox *_curveCombo = nullptr;
    PostExport::FITKPostExportWidget *_plotWidget = nullptr;
    QString _lastLoadedResAbs;
    QPushButton *_exportCsvButton = nullptr;
    QPlainTextEdit *_output = nullptr;
};

#endif // !__BEAMBRIDGE_MAINWINDOW__
