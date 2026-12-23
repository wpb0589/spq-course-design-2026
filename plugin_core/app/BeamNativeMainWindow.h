#ifndef __BEAMNATIVEMAINWINDOW__
#define __BEAMNATIVEMAINWINDOW__

#include "GUIFrame/MainWindow.h"

class QDockWidget;
class SARibbonCategory;

/**
 * @brief AppBeamBridge 原生界面主窗口（B2：FastCAE GUIFrame 原生 Ribbon 工作台）
 *
 * 继承 GUI::MainWindow（SARibbonMainWindow + CentralWidget + 左侧控制面板 + 底部消息面板），
 * 在其上追加：
 *   - Ribbon 页“梁桥分析”与面板“梁桥流程”：校验并生成 req.json / 运行主流程 / 两个内置示例；
 *   - 左侧停靠面板“梁桥受力分析”：复用 BeamBridgeMainWindow（参数/工况表单、极值表、
 *     FastCAE FITKPlotWindow 原生曲线控件与日志区）。
 * 无界面回归（-nogui）与界面冒烟（-uismoke）仍由 CommandLineHandler / BeamBridgeMainWindow 提供。
 */
class BeamNativeMainWindow : public GUI::MainWindow
{
    Q_OBJECT
public:
    explicit BeamNativeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                  QWidget *parent = nullptr);
    ~BeamNativeMainWindow() override = default;

    class BeamBridgeMainWindow *beamPanel() const { return _panel; }

protected:
    void showEvent(QShowEvent *event) override;

private:
    void setupBeamRibbon();

    class BeamBridgeMainWindow *_panel = nullptr;
    QDockWidget *_beamDock = nullptr;
    SARibbonCategory *_beamPage = nullptr;
    bool _firstShown = false;
};

#endif // !__BEAMNATIVEMAINWINDOW__
