#ifndef __BEAMBRIDGE_COMPONENTFACTORY__
#define __BEAMBRIDGE_COMPONENTFACTORY__

#include "FITK_Kernel/FITKAppFramework/FITKComponentFactory.h"

/**
 * @brief 组件工厂：骨架阶段不加载 Radioss/OCC/VTK 等组件，返回空组件列表
 */
class ComponentFactory : public AppFrame::FITKComponentFactory
{
public:
    ComponentFactory() = default;
    ~ComponentFactory() = default;

    QList<AppFrame::FITKComponentInterface *> createComponents() override;
};

#endif // !__BEAMBRIDGE_COMPONENTFACTORY__
