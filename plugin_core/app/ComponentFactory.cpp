#include "ComponentFactory.h"

QList<AppFrame::FITKComponentInterface *> ComponentFactory::createComponents()
{
    // 骨架阶段不加载 OCC / VTK / Radioss 等组件，后续接入界面与后处理组件时在此追加。
    return QList<AppFrame::FITKComponentInterface *>();
}
