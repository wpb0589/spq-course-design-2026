#include "BeamNativeMainWindow.h"
#include "BeamBridgeMainWindow.h"

#include "GUIFrame/SARibbonBarHelper.h"
#include "GUIWidget/ControlPanel.h"
#include "SARibbonBar.h"
#include "SARibbonCategory.h"
#include "SARibbonPannel.h"
#include "SARibbonPannelItem.h"

#include <QAction>
#include <QDockWidget>
#include <QGuiApplication>
#include <QList>
#include <QScreen>
#include <QShowEvent>
#include <QTimer>
#include <QtGlobal>
#include <functional>

BeamNativeMainWindow::BeamNativeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                           QWidget *parent)
    : GUI::MainWindow(parent)
{
    // FastCAE 原生界面在基类构造时已用 PYTHONHOME 初始化内嵌 Python37（Python 控制台页）。
    // 初始化完成后立即从进程环境移除 PYTHONHOME/PYTHONPATH，避免业务子进程
    // （req_cli.py / solve.py / post_export.py，运行在外部 Python 3.x 上）继承后崩溃。
    qunsetenv("PYTHONHOME");
    qunsetenv("PYTHONPATH");

    setWindowTitle(QStringLiteral("AppBeamBridge — 梁桥受力分析（FastCAE 原生界面）"));

    // 复用梁桥业务面板（参数/工况表单 + 极值表 + FITKPlotWindow 曲线 + 日志）
    _panel = new BeamBridgeMainWindow(workDir, reqPath, resPath, this);
    _panel->setWindowFlags(Qt::Widget);
    _beamDock = new QDockWidget(QStringLiteral("梁桥受力分析（参数 / 工况 / 结果）"), this);
    _beamDock->setObjectName(QStringLiteral("BeamWorkbenchDock"));
    _beamDock->setWidget(_panel);
    _beamDock->setAllowedAreas(Qt::LeftDockWidgetArea | Qt::RightDockWidgetArea);
    _beamDock->setFeatures(QDockWidget::DockWidgetMovable | QDockWidget::DockWidgetFloatable | QDockWidget::DockWidgetClosable);
    addDockWidget(Qt::LeftDockWidgetArea, _beamDock);

    setupBeamRibbon();
}

void BeamNativeMainWindow::showEvent(QShowEvent *event)
{
    GUI::MainWindow::showEvent(event);
    if (_firstShown)
        return;
    _firstShown = true;

    // 首次显示：铺满屏幕可用区域，保证业务面板有足够宽度
    if (QScreen *scr = QGuiApplication::primaryScreen())
    {
        const QRect avail = scr->availableGeometry();
        resize(avail.width(), avail.height());
        move(avail.topLeft());
    }

    // 显示后再定位：切到“梁桥分析”Ribbon 页，并把业务面板撑到可读宽度
    QTimer::singleShot(0, this, [this]()
    {
        // 左侧原生 ControlPanel（空装配树）对本应用用处不大：隐藏，把宽度让给梁桥业务面板
        if (QDockWidget *cp = getControlPanel())
            cp->hide();
        if (_beamDock != nullptr)
        {
            const int target = qMax(680, int(width() * 0.68));
            resizeDocks(QList<QDockWidget *>() << _beamDock, QList<int>() << target, Qt::Horizontal);
        }
        if (ribbonBar() != nullptr && _beamPage != nullptr)
            ribbonBar()->showCategory(_beamPage);
    });
}

void BeamNativeMainWindow::setupBeamRibbon()
{
    GUI::SARibbonBarHelper *rb = getRibbonBarHelper();
    if (rb == nullptr)
        return;
    SARibbonCategory *page = rb->addPage(QStringLiteral("梁桥分析"));
    if (page == nullptr)
        return;
    _beamPage = page;
    SARibbonPannel *panel = rb->addPanel(page, QStringLiteral("梁桥流程"));
    if (panel == nullptr)
        return;

    auto addAction = [this, rb, panel](const QString &text, const QString &objectName, const QString &tip,
                                       std::function<void()> fn)
    {
        QAction *act = new QAction(text, this);
        act->setObjectName(objectName);
        act->setToolTip(tip);
        rb->panelAddAction(panel, act, SARibbonPannelItem::Large);
        connect(act, &QAction::triggered, this, [fn]() { fn(); });
    };

    addAction(QStringLiteral("校验表单"), QStringLiteral("actionBeamValidate"),
              QStringLiteral("调用 ui_params/req_cli.py 校验当前表单并写出 req.json"),
              [this]() { if (_panel) _panel->runCurrentForm(true); });
    addAction(QStringLiteral("运行求解"), QStringLiteral("actionBeamRun"),
              QStringLiteral("校验 → solve.py 求解 → post_export 后处理 → FITKPlotWindow 展示"),
              [this]() { if (_panel) _panel->runCurrentForm(false); });
    addAction(QStringLiteral("导入模型"), QStringLiteral("actionBeamImportModel"),
              QStringLiteral("导入梁桥几何模型文件（*.model.json / req.json）：回填桥梁参数并在原生 3D 视图显示梁体"),
              [this]() { if (_panel) _panel->importModel(); });
    addAction(QStringLiteral("简支示例"), QStringLiteral("actionBeamPresetSimply"),
              QStringLiteral("载入内置示例：简支梁全跨均布（V-001）"),
              [this]() { if (_panel) _panel->applyPreset(0); });
    addAction(QStringLiteral("悬臂示例"), QStringLiteral("actionBeamPresetCantilever"),
              QStringLiteral("载入内置示例：悬臂梁自由端集中力（V-003）"),
              [this]() { if (_panel) _panel->applyPreset(1); });

    if (ribbonBar() != nullptr)
        ribbonBar()->showCategory(page);
}
