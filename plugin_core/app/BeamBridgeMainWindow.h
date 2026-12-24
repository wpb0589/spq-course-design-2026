#ifndef __BEAMBRIDGE_MAINWINDOW__
#define __BEAMBRIDGE_MAINWINDOW__

#include <QJsonObject>
#include <QMainWindow>
#include <QString>

#include "BeamReqBuilder.h"

class BeamData;
class QComboBox;
class QLabel;
class QLineEdit;
class QPlainTextEdit;
class QPushButton;
namespace PostExport { class FITKPostExportWidget; }
class QTableWidget;
class QTabWidget;

/**
 * @brief AppBeamBridge 业务面板（FastCAE 原生界面停靠面板，全链路原生）
 *
 * 视图层（View）：只负责表单控件、极值表、FITKPlotWindow 曲线与日志展示；
 * 业务逻辑全部交给 FastCAE Operator 层（OperModel::OperBeamRun，注册名 actionBeamRun /
 * actionBeamValidate / actionBeamPresetSimply / actionBeamPresetCantilever）：
 *  - 按钮与 Ribbon 动作都触发操作器；
 *  - 操作器通过数据对象 BeamData（FITKAbstractDataObject，全局数据 GDTOther+1）读写表单/结果；
 *  - 本面板监听 BeamData::dataChanged / logAppended / formUpdated 刷新界面。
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
     * @brief 以当前表单执行“校验并生成 req.json”（buildOnly=true）或完整主流程（经操作器）
     */
    bool runCurrentForm(bool buildOnly);

    /**
     * @brief 导入梁桥几何模型文件（*.model.json / req.json），经操作器回填参数并在 3D 视图显示梁体
     * @param filePath 模型文件路径（相对 workDir 或绝对路径）；为空时由操作器弹出文件对话框
     */
    bool importModel(const QString &filePath = QString());

    /**
     * @brief 模型导入冒烟回归（-modelsmoke）：导入模型文件与 req.json，校验表单回填、3D 显示并保存截图/报告
     */
    bool runModelImportSmoke(const QString &outDir);

    QJsonObject lastReq() const { return _lastReq; }
    QJsonObject lastRes() const { return _lastRes; }
    QString lastSummary() const { return _lastSummary; }
    QString currentResultCaseId() const;

    /**
     * @brief 无人工点击的 GUI 冒烟回归：依次载入两个示例、执行完整流程、保存截图与报告后退出
     * @return 全部成功返回 true
     */
    bool runUiSmoke(const QString &outDir);

public slots:
    /** 把当前表单控件与路径同步到 BeamData（由操作器经 Qt 元对象调用，或按钮触发前调用） */
    void syncFormToData();

private slots:
    void onAddCase();
    void onRemoveCase();
    void onAddCombination();
    void onRemoveCombination();
    void onValidateOnly();
    void onRunClicked();
    void onPresetSimplyUniform();
    void onPresetCantileverTip();
    void onImportModel();
    void onBrowseReq();
    void onBrowseRes();
    void onBrowseOutDir();
    void onBridgeTypeChanged(int index);

    // 数据对象 BeamData 的信号槽（Operator -> Data -> View）
    void onBeamDataChanged();
    void onBeamLogAppended(const QString &text);
    void onBeamFormUpdated();

private:
    BeamFormData collectForm() const;
    void setForm(const BeamFormData &data);
    void appendLog(const QString &text);
    bool runFlow(bool buildOnly);
    bool triggerOperator(const QString &key);
    void populateResultArea();
    void updateSvgPreview();
    QString caseName(const QString &caseId) const;
    QString absInWorkDir(const QString &path) const;
    const BeamPreset *presetByKey(const QString &key) const;

    QString _workDir;
    bool _silentMode = false;
    BeamData *_beam = nullptr;

    // 预设数据（来源 ui_params/presets.py，经 req_cli.py --form-spec 读取；失败时回退内置）
    QList<BeamPreset> _presets;
    bool _presetsFromSpec = false;

    // 最近一次运行结果（由 BeamData 同步而来，供界面与 -uismoke 读取）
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
    QTableWidget *_comboTable = nullptr;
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
    QTabWidget *_resultTabs = nullptr;   ///< 结果页子页签（0 曲线 / 1 全部工况极值表）
    PostExport::FITKPostExportWidget *_plotWidget = nullptr;
    QString _lastLoadedResStamp;   // 最近一次加载到曲线控件的结果文件指纹（路径|mtime|大小），文件重写后需重载
    QPlainTextEdit *_output = nullptr;
};

#endif // !__BEAMBRIDGE_MAINWINDOW__
