#include "GlobalDataFactory.h"

#include "FITK_Interface/FITKInterfaceGeometry/FITKGeoCommandList.h"
#include "FITK_Component/FITKRadiossData/FITKRadiossCase.h"
#include "FITK_Component/FITKRadiossData/FITKRadiossPostData.h"
#include "FITK_Kernel/FITKAppFramework/FITKGlobalData.h"
#include "BeamData.h"

Core::FITKAbstractDataObject *GlobalDataFactory::createMeshData()
{
    return nullptr;
}

Core::FITKAbstractDataObject *GlobalDataFactory::createGeoData()
{
    return new Interface::FITKGeoCommandList;
}

Core::FITKAbstractDataObject *GlobalDataFactory::createPhysicsData()
{
    return new Radioss::FITKRadiossCase;
}

Core::FITKAbstractDataObject *GlobalDataFactory::createPostData()
{
    return new Radioss::FITKRadiossPostData;
}

QHash<int, Core::FITKAbstractDataObject *> GlobalDataFactory::createOtherData()
{
    // 个性化数据对象：梁桥分析数据（表单 / req / res / 状态），挂到全局数据总线 GDTOther + 1
    QHash<int, Core::FITKAbstractDataObject *> others;
    others.insert(AppFrame::FITKGlobalDT::GDTOther + 1, new BeamData);
    return others;
}
