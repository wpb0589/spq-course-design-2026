#include "ComponentFactory.h"

#include "FITK_Kernel/FITKAppFramework/FITKAppFramework.h"
#include "FITK_Kernel/FITKAppFramework/FITKGlobalData.h"
#include "FITK_Component/FITKCompMessageWidget/FITKConsoleComponent.h"
#include "FITK_Component/FITKRenderWindowVTK/FITKGraph3DWindowInterface.h"
#include "FITK_Component/FITKGeoCompOCC/FITKGeoCompOCCInterface.h"
#include "FITK_Component/FITKGmshExeDriver/FITKMeshGenGmshExecInterface.h"
#include "FITK_Component/FITKGmshMshIO/FITKGmshMshIOInterface.h"
#include "FITK_Component/FITKPlotWindow/FITKPlotWindowsInterface.h"
#include "FITK_Component/FITKRadiossRadIO/FITKRadiossRadIoInterface.h"
#include "FITK_Component/FITKRadiossLSDynaTransfer/FITKRadiossLSDynaIOInterface.h"
#include "FITK_Component/FITKRadiossDataIOHDF5/FITKRadiossDataHDF5Interface.h"
#include "FITK_Component/FITKGeoOCCIOHDF5/FITKOCCIOHDF5Interface.h"
#include "FITK_Component/FITKNastranBDFIO/FITKNastranBDFIOInterface.h"
#include "FITK_Component/FITKAbaqusRadiossDataMapper/FITKAbaqusRadiossDataMapperInterface.h"
#include "FITK_Component/FITKMeshIO/FITKMeshIOInterface.h"
#include "FITK_Component/FITKAbaqusIOINP/FITKAbaqusIOINPInterface.h"
#include "OperatorsModel/OperatorModelInterface.h"
#include "OperatorsGUI/OpersGUIInterface.h"

QList<AppFrame::FITKComponentInterface *> ComponentFactory::createComponents()
{
    // B2 原生界面（GUIFrame/GUIWidget）需要以下组件：消息控制台、VTK 三维窗口（CentralWidget 的
    // GraphArea 依赖组件 "Graph3DWindowVTK"）、FITKPlotWindow 图表窗口、OCC/Gmsh/IO 组件与操作器。
    QList<AppFrame::FITKComponentInterface *> componentList;

    componentList << new Comp::ConsoleComponent(FITKAPP->getGlobalData()->getMainWindow());
    componentList << new Comp::FITKGraph3DWindowInterface;
    componentList << new OCC::FITKGeoCompOCCInterface;
    componentList << new Radioss::FITKRadiossRadIoInterface;
    componentList << new Radioss::FITKRadiossLSDynaIOInterface;
    componentList << new Gmsh::FITKMeshGenGmshExecInterface;
    componentList << new Gmsh::FITKGmshMshIOInterface;
    componentList << new Plot::FITKPlotWindowsInterface;
    componentList << new OperModel::OpersModelInterface;
    componentList << new GUIOper::OperGUIInterface;
    componentList << new IO::FITKRadiossDataHDF5Interface;
    componentList << new IO::FITKOCCIOHDF5Interface;
    componentList << new Nastran::FITKNastranBDFIOInterface;
    componentList << new AbaqusRadiossDataMapper::FITKAbaqusRadiossDataMapperInterface;
    componentList << new IO::FITKMeshIOInterface;
    componentList << new IO::FITKAbaqusINPIO;

    return componentList;
}
