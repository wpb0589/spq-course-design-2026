#ifndef __BEAM_VIEW_ADAPTOR_H__
#define __BEAM_VIEW_ADAPTOR_H__

#include "FITK_Kernel/FITKAdaptor/FITKAbstractViewAdaptor.h"
#include "FITK_Kernel/FITKAdaptor/FITKViewAdaptorFactory.h"

/**
 * @brief 梁桥可视化适配器（FastCAE 可视化适配器层）
 *
 * 把 BeamData 数据对象（梁参数 L/b/h + res.json 首个成功工况的挠度曲线 w(x)）
 * 转换为原生 3D 视图（FITKGraph3DWindowVTK）中的可视化对象：梁体包围盒 + 变形后的挠曲线。
 * 注册到 FITKViewAdaptorFactory（类型 BeamModel，数据类 BeamData）。
 */
class BeamViewAdaptor : public Adaptor::FITKAbstractViewAdaptor
{
public:
    explicit BeamViewAdaptor() = default;
    ~BeamViewAdaptor() override = default;

    QString getAdaptorClass() override;
    Adaptor::FITKAdaptorType getAdaptorType() override;

    /** 将 BeamData 渲染到原生 3D 视图（无 3D 视图/数据缺失时返回 false，不影响主流程） */
    bool adapt() override;
};

Register2FITKViewAdaptorFactory(BeamModel, BeamData, BeamViewAdaptor);

#endif // !__BEAM_VIEW_ADAPTOR_H__
