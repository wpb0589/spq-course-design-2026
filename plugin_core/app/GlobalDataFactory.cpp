#include "GlobalDataFactory.h"

// 骨架阶段使用 FITKAbstractGlobalDataFactory 的默认实现（全部返回空数据对象）。
// 后续接入建模/求解模块时，在此重写 createMeshData/createPhysicsData 等接口。
