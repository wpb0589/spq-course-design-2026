#ifndef __BEAMBRIDGE_GLOBALDATAFACTORY__
#define __BEAMBRIDGE_GLOBALDATAFACTORY__

#include "FITK_Kernel/FITKAppFramework/FITKAbstractGlobalDataFactory.h"

/**
 * @brief 全局数据工厂：骨架阶段不创建几何/网格/物理数据，保留扩展入口
 */
class GlobalDataFactory : public AppFrame::FITKAbstractGlobalDataFactory
{
public:
    GlobalDataFactory() = default;
    ~GlobalDataFactory() = default;
};

#endif // !__BEAMBRIDGE_GLOBALDATAFACTORY__
