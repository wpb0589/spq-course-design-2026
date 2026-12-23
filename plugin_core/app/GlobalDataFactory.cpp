#include "GlobalDataFactory.h"

#include "FITK_Interface/FITKInterfaceGeometry/FITKGeoCommandList.h"
#include "FITK_Component/FITKRadiossData/FITKRadiossCase.h"
#include "FITK_Component/FITKRadiossData/FITKRadiossPostData.h"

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
    return QHash<int, Core::FITKAbstractDataObject *>();
}
