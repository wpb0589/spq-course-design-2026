#ifndef __BEAMBRIDGE_GLOBALDATAFACTORY__
#define __BEAMBRIDGE_GLOBALDATAFACTORY__

#include "FITK_Kernel/FITKAppFramework/FITKAbstractGlobalDataFactory.h"

/**
 * @brief 全局数据工厂（B2 原生界面 + 全链路原生）：与参考应用 APPRadioss 一致，创建几何命令列表、
 *        Radioss 算例数据与后处理数据，保证 GUIFrame/GUIWidget 的 ControlPanel / CentralWidget
 *        初始化时全局数据对象非空；createOtherData() 额外创建个性化数据对象 BeamData
 *        （键 AppFrame::FITKGlobalDT::GDTOther + 1，经 FITKDataFactory 的 "BEAM" 类型创建）。
 */
class GlobalDataFactory : public AppFrame::FITKAbstractGlobalDataFactory
{
public:
    GlobalDataFactory() = default;
    ~GlobalDataFactory() = default;

    Core::FITKAbstractDataObject *createMeshData() override;
    Core::FITKAbstractDataObject *createGeoData() override;
    Core::FITKAbstractDataObject *createPhysicsData() override;
    Core::FITKAbstractDataObject *createPostData() override;
    QHash<int, Core::FITKAbstractDataObject *> createOtherData() override;
};

#endif // !__BEAMBRIDGE_GLOBALDATAFACTORY__
