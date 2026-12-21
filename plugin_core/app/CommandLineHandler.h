#ifndef __BEAMBRIDGE_COMMANDLINEHANDLER__
#define __BEAMBRIDGE_COMMANDLINEHANDLER__

#include "FITK_Kernel/FITKAppFramework/FITKCommandLineHandler.h"

/**
 * @brief 命令行处理器：支持 -nogui 端到端执行主流程并返回退出码
 */
class CommandLineHandler : public AppFrame::FITKCommandLineHandler
{
public:
    explicit CommandLineHandler() = default;
    virtual ~CommandLineHandler() = default;

    void exec() override;

    bool ranNoGui() const { return _ranNoGui; }
    int exitCode() const { return _exitCode; }

private:
    bool _ranNoGui = false;
    int _exitCode = 0;
};

#endif // !__BEAMBRIDGE_COMMANDLINEHANDLER__
