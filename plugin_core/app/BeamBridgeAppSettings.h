#ifndef __BEAMBRIDGE_APPSETTINGS__
#define __BEAMBRIDGE_APPSETTINGS__

#include "FITK_Kernel/FITKAppFramework/FITKAppSettings.h"

/**
 * @brief 应用设置：读写可执行程序目录下的 AppBeamBridge.ini
 */
class BeamBridgeAppSettings : public AppFrame::FITKAppSettings
{
public:
    explicit BeamBridgeAppSettings() = default;
    virtual ~BeamBridgeAppSettings() = default;

    void read() override;
};

#endif // !__BEAMBRIDGE_APPSETTINGS__
