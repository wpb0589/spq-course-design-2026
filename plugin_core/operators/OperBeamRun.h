#ifndef __OPER_BEAM_RUN_H__
#define __OPER_BEAM_RUN_H__

#include "FITK_Kernel/FITKCore/FITKOperatorRepo.h"
#include "FITK_Kernel/FITKCore/FITKActionOperator.h"

class BeamData;

namespace OperModel
{
    /**
     * @brief 梁桥分析数据操作器（FastCAE Operator 层，OperatorsModel）
     *
     * 注册到 FITKOperatorRepo 的 4 个动作名与 Ribbon / 面板按钮的 QAction objectName 一一对应：
     *   actionBeamValidate       校验表单并生成 req.json（经 BeamJsonIOAdaptor 写表单 + req_cli.py）
     *   actionBeamRun            运行主流程（校验 → solve.py 驱动 → 后处理 → 写入 BeamData → 可视化适配器）
     *   actionBeamPresetSimply   载入简支梁全跨均布示例（ui_params/presets.py）
     *   actionBeamPresetCantilever 载入悬臂梁自由端集中力示例
     *   actionBeamImportModel    导入梁桥几何模型文件（*.model.json / req.json），回填参数并在原生 3D 视图显示梁体
     *
     * 业务逻辑全部在本操作器内完成：读取 BeamData.form / 路径，调用 BeamReqBuilder、BeamRunController
     * （内部经 FITKProgramTaskManager 创建 BeamSolverDriver）、BeamJsonIOAdaptor、BeamViewAdaptor，
     * 把结果写回 BeamData 并发出 dataChanged()/logAppended()/formUpdated()，界面仅作展示。
     */
    class OperBeamRun : public Core::FITKActionOperator
    {
    public:
        explicit OperBeamRun() = default;
        ~OperBeamRun() override = default;

        bool execGUI() override;
        bool execProfession() override;

    private:
        bool runFlow(BeamData *beam, bool buildOnly);
        bool applyPreset(BeamData *beam, int index);
        bool importModel(BeamData *beam);
        int runPostExport(BeamData *beam, const QString &resPath, const QString &outDir,
                          QString *stdoutText, QString *stderrText);
        void applyViewAdaptor(BeamData *beam);
        void appendLog(BeamData *beam, const QString &text);
        void setStatus(BeamData *beam, const QString &text, bool error);
    };

    // 动作名与 Ribbon QAction objectName 一致，ActionEventHandler 按名称从仓库取操作器
    Register2FITKOperatorRepo(actionBeamValidate, OperBeamRun);
    Register2FITKOperatorRepo(actionBeamRun, OperBeamRun);
    Register2FITKOperatorRepo(actionBeamPresetSimply, OperBeamRun);
    Register2FITKOperatorRepo(actionBeamPresetCantilever, OperBeamRun);
    Register2FITKOperatorRepo(actionBeamImportModel, OperBeamRun);
}

#endif // !__OPER_BEAM_RUN_H__
