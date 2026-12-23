#ifndef __BEAM_DATA_H__
#define __BEAM_DATA_H__

#include "OperatorsModelAPI.h"
#include "FITK_Kernel/FITKCore/FITKAbstractDataObject.h"
#include "FITK_Kernel/FITKCore/FITKDataFactory.h"
#include "BeamReqBuilder.h"

#include <QJsonObject>
#include <QString>

/**
 * @brief 梁桥分析数据对象（FastCAE 个性化数据层）
 *
 * 继承自 Core::FITKAbstractDataObject，构造时自动进入全局数据仓库（FITKDataRepo）；
 * 由 GlobalDataFactory::createOtherData() 以 GDTOther + 1 挂到全局数据总线（FITKGlobalData）。
 * 承载：当前表单（BeamFormData）、输入/输出路径、req.json / res.json（QJsonObject）、
 * 最近一次运行的摘要与状态栏文案；界面（BeamBridgeMainWindow）与操作器（OperBeamRun）
 * 都只通过本对象交换数据，二者之间不直接依赖。
 */
class OperatorsModelAPI BeamData : public Core::FITKAbstractDataObject
{
    Q_OBJECT
public:
    explicit BeamData(const int parentDataID = -1);
    ~BeamData() override = default;

    /** 数据工厂 / IO 适配器 / 可视化适配器共用的类名标识 */
    QString getClassName() override { return QStringLiteral("BeamData"); }

    // ---- 输入表单（界面 → 数据对象；操作器读取） ----
    BeamFormData form;

    // ---- 路径（相对 workDir 或绝对路径） ----
    QString workDir;
    QString reqPath;
    QString resPath;
    QString outDir = QStringLiteral("out/post_export");

    // ---- 最近一次执行结果 ----
    QJsonObject req;                 ///< req.json 内容（经 BeamJsonIOAdaptor 读入）
    QJsonObject res;                 ///< res.json 内容（经 BeamJsonIOAdaptor 读入）
    QString lastSummary;             ///< 面向界面 / -nogui 的摘要
    QString lastResRelPath;          ///< 最近一次成功求解对应的 res.json 路径
    bool lastRunOk = false;
    int lastPostRc = -1;             ///< 最近一次完整流程 post_export 退出码（未执行为 -1）
    bool switchToResultTab = false;  ///< 完整流程成功后界面是否切到“结果展示”页

    // ---- 模型管理（几何模型文件导入） ----
    QString pendingImportPath;       ///< 操作器待导入的模型文件路径（-modelsmoke / 程序化调用；为空时弹出文件对话框）
    QString modelFilePath;           ///< 最近一次成功导入的模型文件路径（相对 workDir 或绝对路径）
    QString modelName;               ///< 最近一次成功导入的模型名称
    bool lastImportOk = false;       ///< 最近一次导入是否成功
    bool lastViewOk = false;         ///< 最近一次可视化适配器（BeamViewAdaptor）是否成功绘制
    int lastViewCurveCount = 0;      ///< 最近一次 3D 视图中绘制的挠曲线条数（每个成功工况一条）

    // ---- 状态栏 ----
    QString statusText;
    bool statusError = false;

    // ---- 日志（同步追加，供无界面回放/调试） ----
    QString logText;

    // ---- 界面提示控制（-uismoke 时静默，不弹 QMessageBox） ----
    bool silentMode = false;

signals:
    /** 数据对象内容变化：界面据此刷新极值表 / 曲线 / 状态栏 */
    void dataChanged();
    /** 追加一行运行日志 */
    void logAppended(const QString &text);
    /** 表单被操作器（如预设）改写：界面据此把 form 回填到控件 */
    void formUpdated();

private:
    Q_DISABLE_COPY(BeamData)
};

// 注册到 FastCAE 数据工厂（key = BEAM），可通过 FITKDataFactory::create("BEAM") 创建
Register2FITKDataFactory(BEAM, BeamData);

#endif // !__BEAM_DATA_H__
