/*
AppBeamBridge - SPQ 2026 课程设计第 08 组（梁桥受力分析）
FastCAE 应用骨架入口：主流程为 读 req.json -> 外部进程调用 solve.py -> 读 res.json。
*/

#include "FITK_Kernel/FITKAppFramework/FITKAppFramework.h"
#include "FITK_Kernel/FITKAppFramework/FITKAbstractMainWinGenerator.h"
#include "MainWindowGenerator.h"
#include "GlobalDataFactory.h"
#include "ComponentFactory.h"
#include "BeamBridgeAppSettings.h"
#include "CommandLineHandler.h"
#include "BeamRunController.h"

#include <QCoreApplication>
#include <QStringList>
#include <cstdio>

namespace
{
    void printBeamHelp()
    {
        const QByteArray help = QStringLiteral(
            "AppBeamBridge - FastCAE 梁桥受力分析应用骨架\n"
            "用法:\n"
            "  AppBeamBridge.exe [选项]\n"
            "选项:\n"
            "  -nogui              无界面运行主流程（读 req.json -> 调 solve.py -> 读 res.json）\n"
            "  -in <req.json>      请求文件（-nogui 默认 fixtures/req_simple_uniform.json；GUI 未指定时默认 out/req.json，避免覆盖只读样例）\n"
            "  -out <res.json>     结果文件，默认 out/res.json\n"
            "  -workdir <dir>      仓库根目录（包含 model_solver/solve.py），默认自动查找\n"
            "  -uismoke <dir>      GUI 冒烟回归：均布/悬臂两示例、后处理失败、非法输入、多工况刷新、荷载组合与偏置集中力尖角共 6 项，保存截图/报告后退出\n"
            "  -modelsmoke <dir>   模型导入冒烟回归：导入模型文件 / req.json、非法模型拒绝共 3 项，校验参数回填与 3D 梁体显示后退出\n"
            "  -help               显示本帮助\n"
            "退出码（-nogui / -uismoke）: 0 成功；2 输入校验或工况计算失败；3 运行/读写异常\n").toUtf8();
        fwrite(help.constData(), 1, static_cast<size_t>(help.size()), stdout);
        fflush(stdout);
    }

    bool hasHelpArg(int argc, char *argv[])
    {
        for (int i = 1; i < argc; ++i)
        {
            const QString a = QString::fromLocal8Bit(argv[i]);
            if (a == "-help" || a == "--help" || a == "-h" || a == "/?")
                return true;
        }
        return false;
    }
}

int main(int argc, char *argv[])
{
    if (hasHelpArg(argc, argv))
    {
        printBeamHelp();
        return 0;
    }

    AppFrame::FITKAbstractMainwindowGenerator::EnableHighDPIScaling();
    AppFrame::FITKApplication app(argc, argv);
    app.setStyle("Fusion");
    app.setApplicationName("AppBeamBridge");
    app.setOrganizationName("SPQ-2026-G08");

    const QStringList args = QCoreApplication::arguments();
    const QString workDir = BeamRunController::resolveWorkDir(args, QCoreApplication::applicationDirPath());
    // GUI 主流程会把表单校验结果写入“请求 req.json”路径；未显式指定 -in 时默认 out/req.json，
    // 避免默认路径落在只读样例 fixtures/req_simple_uniform.json 上、一运行就把样例覆盖掉。
    // （-nogui 默认输入仍为 fixtures/req_simple_uniform.json，见 CommandLineHandler，只读不写。）
    const QString reqArg = BeamRunController::optionValue(args, "in", QString());
    const QString reqPath = reqArg.isEmpty() ? QStringLiteral("out/req.json") : reqArg;
    const QString resPath = BeamRunController::optionValue(args, "out", QStringLiteral("out/res.json"));
    const QString uiSmokeDir = BeamRunController::optionValue(args, "uismoke", QString());
    app.setProperty("BeamWorkDir", workDir);
    app.setProperty("BeamReqPath", reqPath);
    app.setProperty("BeamResPath", resPath);
    if (!uiSmokeDir.isEmpty())
        app.setProperty("BeamUiSmokeDir", uiSmokeDir);
    const QString modelSmokeDir = BeamRunController::optionValue(args, "modelsmoke", QString());
    if (!modelSmokeDir.isEmpty())
        app.setProperty("BeamModelSmokeDir", modelSmokeDir);

    // 注册程序的主要组件和设置（骨架阶段仅使用 FITK 内核与主流程，不加载 Radioss 组件）
    app.regMainWindowGenerator(new MainWindowGenerator);
    app.regGlobalDataFactory(new GlobalDataFactory);
    app.regComponentsFactory(new ComponentFactory);
    app.regAppSettings(new BeamBridgeAppSettings);
    CommandLineHandler *handler = new CommandLineHandler;
    app.regCommandLineHandler(handler);
    app.setPluginKey("BeamBridgeAppPlugin");

    const int ret = app.exec();
    // 框架在 -nogui 模式下不会进入事件循环，返回 -1；此处返回主流程真实退出码
    if (handler->ranNoGui())
        return handler->exitCode();
    return ret;
}
