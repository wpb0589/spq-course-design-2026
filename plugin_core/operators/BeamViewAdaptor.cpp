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

#include <algorithm>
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

    // 单个成功结果的挠曲线点：原采样 (x, w) + 可选 meta.plot_points 关键点
    // （使集中力处/网格外挠度极值点也落在 3D 挠曲线上；无 plot_points 时保持原采样）
    QList<QPair<double, double> > resultCurvePoints(const QJsonObject &r)
    {
        QList<QPair<double, double> > pts;
        const QJsonArray xs = r.value(QStringLiteral("x")).toArray();
        const QJsonArray ws = r.value(QStringLiteral("w")).toArray();
        const int n = qMin(xs.size(), ws.size());
        if (n < 2)
            return pts;
        const QJsonArray plotPoints = r.value(QStringLiteral("meta")).toObject()
                                          .value(QStringLiteral("plot_points")).toArray();
        if (plotPoints.isEmpty())
        {
            for (int i = 0; i < n; ++i)
                pts.append(qMakePair(xs.at(i).toDouble(), ws.at(i).toDouble()));
            return pts;
        }
        double maxAbsX = 0.0;
        for (int i = 0; i < n; ++i)
            maxAbsX = qMax(maxAbsX, std::fabs(xs.at(i).toDouble()));
        for (const QJsonValue &v : plotPoints)
            maxAbsX = qMax(maxAbsX, std::fabs(v.toObject().value(QStringLiteral("x")).toDouble()));
        const double tol = 1e-9 * qMax(1.0, maxAbsX);
        for (int i = 0; i < n; ++i)
        {
            const double x = xs.at(i).toDouble();
            bool replaced = false;
            for (const QJsonValue &v : plotPoints)
            {
                if (std::fabs(x - v.toObject().value(QStringLiteral("x")).toDouble()) <= tol)
                {
                    replaced = true;
                    break;
                }
            }
            if (!replaced)
                pts.append(qMakePair(x, ws.at(i).toDouble()));
        }
        for (const QJsonValue &v : plotPoints)
        {
            const QJsonObject obj = v.toObject();
            if (obj.value(QStringLiteral("x")).isDouble() && obj.value(QStringLiteral("w")).isDouble())
                pts.append(qMakePair(obj.value(QStringLiteral("x")).toDouble(), obj.value(QStringLiteral("w")).toDouble()));
        }
        std::stable_sort(pts.begin(), pts.end(),
                         [](const QPair<double, double> &a, const QPair<double, double> &b)
                         {
                             return a.first < b.first;
                         });
        return pts;
    }

    // 在一个渲染器中添加梁体（灰蓝半透明长方体）与各成功工况变形后的挠曲线
    // 返回值：实际绘制的挠曲线条数（-1 表示渲染器为空/失败）
    int addBeamActors(vtkRenderer *ren, double L, double b, double h,
                      const QJsonObject &res)
    {
        if (ren == nullptr)
            return -1;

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

        // 2) 各成功工况的挠曲线（x / w）：
        //    - 每个成功工况一条曲线（不再只画第一个），颜色区分（LC1 红、LC2 蓝、LC3 绿…）；
        //    - 所有工况共用同一缩放系数（按全部成功工况的最大 |w| 映射到约 0.15L），
        //      这样荷载越大/变形越大的工况曲线越深，便于直接比较。
        const QJsonArray results = res.value(QStringLiteral("results")).toArray();
        double maxWAll = 0.0;
        for (const QJsonValue &val : results)
        {
            const QJsonObject r = val.toObject();
            if (!r.value(QStringLiteral("ok")).toBool(false))
                continue;
            const QJsonArray ws = r.value(QStringLiteral("w")).toArray();
            for (int i = 0; i < ws.size(); ++i)
                maxWAll = qMax(maxWAll, std::fabs(ws.at(i).toDouble()));
            const QJsonArray pps = r.value(QStringLiteral("meta")).toObject()
                                       .value(QStringLiteral("plot_points")).toArray();
            for (const QJsonValue &pv : pps)
            {
                const QJsonValue wv = pv.toObject().value(QStringLiteral("w"));
                if (wv.isDouble())
                    maxWAll = qMax(maxWAll, std::fabs(wv.toDouble()));
            }
        }
        const double scale = (maxWAll > 1e-12) ? (0.15 * L / maxWAll) : 0.0;

        static const double kCurveColors[][3] = {
            {0.86, 0.18, 0.18},   // 红：第 1 个成功工况
            {0.10, 0.45, 0.85},   // 蓝：第 2 个
            {0.13, 0.62, 0.32},   // 绿：第 3 个
            {0.93, 0.55, 0.08},   // 橙：第 4 个
            {0.55, 0.25, 0.75},   // 紫：第 5 个
            {0.10, 0.65, 0.68},   // 青：第 6 个
        };
        const int kColorCount = int(sizeof(kCurveColors) / sizeof(kCurveColors[0]));

        int drawn = 0;
        for (const QJsonValue &val : results)
        {
            const QJsonObject r = val.toObject();
            if (!r.value(QStringLiteral("ok")).toBool(false))
                continue;
            const QList<QPair<double, double> > curvePts = resultCurvePoints(r);
            const int n = curvePts.size();
            if (n < 2)
                continue;

            vtkSmartPointer<vtkPoints> pts = vtkSmartPointer<vtkPoints>::New();
            vtkSmartPointer<vtkIdList> ids = vtkSmartPointer<vtkIdList>::New();
            for (int i = 0; i < n; ++i)
            {
                const double x = curvePts.at(i).first;
                const double w = curvePts.at(i).second;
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
            const double *c = kCurveColors[drawn % kColorCount];
            lineActor->GetProperty()->SetColor(c[0], c[1], c[2]);
            lineActor->GetProperty()->SetLineWidth(drawn == 0 ? 3.0 : 2.4);
            ren->AddActor(lineActor);
            g_beamActors[ren].append(lineActor);
            ++drawn;
        }
        return drawn;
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
    int maxCurves = 0;
    for (Comp::FITKGraph3DWindowVTK *win : wins)
    {
        if (win == nullptr)
            continue;
        // 取最上层渲染图层（与 FastCAE addObject 一致：getVTKRenderer(getRenderCount() - 1)）
        vtkRenderer *ren = win->getVTKRenderer(win->getRenderCount() - 1);
        if (ren == nullptr)
            continue;
        clearActors(ren);
        const int curves = addBeamActors(ren, L, b, h, beam->res);
        if (curves < 0)
            continue;
        ren->ResetCamera();
        win->reRender();
        win->update();
        anyOk = true;
        maxCurves = qMax(maxCurves, curves);
    }
    beam->lastViewOk = anyOk;
    beam->lastViewCurveCount = maxCurves;
    return anyOk;
}
