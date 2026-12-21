#ifndef __BEAMBRIDGE_MAINWINDOWGENERATOR__
#define __BEAMBRIDGE_MAINWINDOWGENERATOR__

#include "FITK_Kernel/FITKAppFramework/FITKAbstractMainWinGenerator.h"

/**
 * @brief 主窗口生成器：创建 AppBeamBridge 骨架主窗口
 */
class MainWindowGenerator : public AppFrame::FITKAbstractMainwindowGenerator
{
public:
    explicit MainWindowGenerator();
    ~MainWindowGenerator() = default;

    QWidget *genMainWindow() override;
    bool showPreSettingPage() override;
    QString getQssStyle() override;
};

#endif // !__BEAMBRIDGE_MAINWINDOWGENERATOR__
