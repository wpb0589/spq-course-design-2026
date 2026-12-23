#include "BeamViewAdaptor.h"
#include "BeamData.h"

#include "FITK_Kernel/FITKAppFramework/FITKAppFramework.h"
#include "FITK_Kernel/FITKAppFramework/FITKGlobalData.h"
#include "FITK_Component/FITKRenderWindowVTK/FITKGraph3DWindowVTK.h"

#include <QHash>
#include <QJsonArray>
#include <QJsonObject>
#include <QJsonValue>
#include <QList>
#include <QWidget>

#include <vtkActor.h>
#include <vtkCellArray.h>
#include <vtkCubeSource.h>
#include <vtkIdList.h>
#include <vtkPoints.h>
#include <vtkPolyData.h>
#include <vtkPolyDataMapper.h>
#include <vtkProperty.h>
#include <vtkRenderer.h>
#include <vtkSmartPointer.h>

#include <cmath>

namespace
{
    // 本适配器添加到各 3D 视图渲染器上的 actor（重绘前按渲染器移除，避免重复叠加）
    QHash<vtkRenderer *, QList<vtkActor *> > g_beamActors;

    void clearActors(vtkRenderer *ren)
    {
        if (ren == nullptr)
            return;
        const QList<vtkActor *> old = g_beamActors.take(ren);
        for (vtkActor *a : old)
        {
            if (a == nullptr)
                continue;
            if (ren->HasViewProp(a))
                ren->RemoveActor(a);
            a->Delete();
        }
    }

    // 在一个渲染器中添加梁体（灰蓝半透明长方体）与变形后的挠曲线（红色折线）
    bool addBeamActors(vtkRenderer *ren, double L, double b, double h,
                       const QJsonObject &res)
    {
        if (ren == nullptr)
            return false;

        // 1) 梁体（x∈[0,L]，y∈[-b/2,b/2]，z∈[-h/2,h/2]）
        vtkSmartPointer<vtkCubeSource> cube = vtkSmartPointer<vtkCubeSource>::New();
        cube->SetBounds(0.0, L, -0.5 * b, 0.5 * b, -0.5 * h, 0.5 * h);
        vtkSmartPointer<vtkPolyDataMapper> bodyMapper = vtkSmartPointer<vtkPolyDataMapper>::New();
        bodyMapper->SetInputConnection(cube->GetOutputPort());
        vtkActor *body = vtkActor::New();
        body->SetMapper(bodyMapper);
        body->GetProperty()->SetColor(0.62, 0.72, 0.86);
        body->GetProperty()->SetOpacity(0.85);
        ren->AddActor(body);
        g_beamActors[ren].append(body);

        // 2) 挠曲线（取 res.json 第一个成功工况的 x / w，按最大挠度缩放到约 0.15L 便于观察）
        const QJsonArray results = res.value(QStringLiteral("results")).toArray();
        for (const QJsonValue &val : results)
        {
            const QJsonObject r = val.toObject();
            if (!r.value(QStringLiteral("ok")).toBool(false))
                continue;
            const QJsonArray xs = r.value(QStringLiteral("x")).toArray();
            const QJsonArray ws = r.value(QStringLiteral("w")).toArray();
            const int n = qMin(xs.size(), ws.size());
            if (n < 2)
                break;

            double maxW = 0.0;
            for (int i = 0; i < n; ++i)
                maxW = qMax(maxW, std::fabs(ws.at(i).toDouble()));
            const double scale = (maxW > 1e-12) ? (0.15 * L / maxW) : 0.0;

            vtkSmartPointer<vtkPoints> pts = vtkSmartPointer<vtkPoints>::New();
            vtkSmartPointer<vtkIdList> ids = vtkSmartPointer<vtkIdList>::New();
            for (int i = 0; i < n; ++i)
            {
                const double x = xs.at(i).toDouble();
                const double w = ws.at(i).toDouble();
                pts->InsertNextPoint(x, 0.0, -w * scale);
                ids->InsertNextId(i);
            }
            vtkSmartPointer<vtkCellArray> lines = vtkSmartPointer<vtkCellArray>::New();
            lines->InsertNextCell(ids);
            vtkSmartPointer<vtkPolyData> lineData = vtkSmartPointer<vtkPolyData>::New();
            lineData->SetPoints(pts);
            lineData->SetLines(lines);
            vtkSmartPointer<vtkPolyDataMapper> lineMapper = vtkSmartPointer<vtkPolyDataMapper>::New();
            lineMapper->SetInputData(lineData);
            vtkActor *lineActor = vtkActor::New();
            lineActor->SetMapper(lineMapper);
            lineActor->GetProperty()->SetColor(0.86, 0.18, 0.18);
            lineActor->GetProperty()->SetLineWidth(3.0);
            ren->AddActor(lineActor);
            g_beamActors[ren].append(lineActor);
            break;
        }
        return true;
    }
}

QString BeamViewAdaptor::getAdaptorClass()
{
    return QStringLiteral("BeamData");
}

Adaptor::FITKAdaptorType BeamViewAdaptor::getAdaptorType()
{
    return Adaptor::FITKAdaptorType::AdaTView;
}

bool BeamViewAdaptor::adapt()
{
    BeamData *beam = getDataObjectAs<BeamData>();
    if (beam == nullptr)
        return false;

    AppFrame::FITKGlobalData *gd = (FITKAPP != nullptr) ? FITKAPP->getGlobalData() : nullptr;
    QWidget *mw = gd ? gd->getMainWindow() : nullptr;
    if (mw == nullptr)
        return false;

    // FastCAE 原生中央区包含前处理 / 后处理两个 3D 视图（PreGraphWidget / PostGraphWidget），
    // 这里把梁体与挠曲线同时画到所有 3D 视图上，切换视图页签都能看到。
    const QList<Comp::FITKGraph3DWindowVTK *> wins = mw->findChildren<Comp::FITKGraph3DWindowVTK *>();
    if (wins.isEmpty())
        return false;

    // 梁几何参数：优先取当前表单，其次 req.json，最后给默认值
    bool okL = false, okB = false, okH = false;
    double L = beam->form.L.trimmed().toDouble(&okL);
    double b = beam->form.b.trimmed().toDouble(&okB);
    double h = beam->form.h.trimmed().toDouble(&okH);
    const QJsonObject bridge = beam->req.value(QStringLiteral("bridge")).toObject();
    if (!okL || L <= 0)
        L = bridge.value(QStringLiteral("L")).toDouble(20.0);
    if (!okB || b <= 0)
        b = bridge.value(QStringLiteral("b")).toDouble(0.3);
    if (!okH || h <= 0)
        h = bridge.value(QStringLiteral("h")).toDouble(0.8);
    if (L <= 0 || b <= 0 || h <= 0)
        return false;

    bool anyOk = false;
    for (Comp::FITKGraph3DWindowVTK *win : wins)
    {
        if (win == nullptr)
            continue;
        // 取最上层渲染图层（与 FastCAE addObject 一致：getVTKRenderer(getRenderCount() - 1)）
        vtkRenderer *ren = win->getVTKRenderer(win->getRenderCount() - 1);
        if (ren == nullptr)
            continue;
        clearActors(ren);
        if (!addBeamActors(ren, L, b, h, beam->res))
            continue;
        ren->ResetCamera();
        win->reRender();
        win->update();
        anyOk = true;
    }
    beam->lastViewOk = anyOk;
    return anyOk;
}
