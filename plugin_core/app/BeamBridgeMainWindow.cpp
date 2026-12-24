#include "BeamBridgeMainWindow.h"
#include "BeamData.h"
#include "BeamFlowSupport.h"

#include "FITK_Kernel/FITKAppFramework/FITKAppFramework.h"
#include "FITK_Kernel/FITKAppFramework/FITKGlobalData.h"
#include "FITK_Kernel/FITKCore/FITKOperatorRepo.h"
#include "FITK_Kernel/FITKCore/FITKActionOperator.h"

#include <QAbstractItemView>
#include <QAction>
#include <QApplication>
#include <QComboBox>
#include <QDateTime>
#include <QDir>
#include <QFile>
#include <QFileDialog>
#include <QFileInfo>
#include <QFont>
#include <QFormLayout>
#include <QGroupBox>
#include <QHBoxLayout>
#include <QHeaderView>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonValue>
#include <QLabel>
#include <QLineEdit>
#include <QMessageBox>
#include <QPlainTextEdit>
#include <QPixmap>
#include <QProcess>
#include <QProcessEnvironment>
#include <QPushButton>
#include <QRegularExpression>
#include <QScrollArea>
#include <QScrollBar>
#include <QSet>
#include <QSignalBlocker>
#include <QStandardPaths>
#include <QSplitter>
#include <QStatusBar>
#include "FITKPostExportWidget.h"
#include <QTableWidget>
#include <QTableWidgetItem>
#include <QTabWidget>
#include <QTimer>
#include <QVBoxLayout>
#include <QWidget>

#include <algorithm>
#include <cmath>

namespace
{
    bool presetNumberEquals(const QJsonValue &actual, const QJsonValue &expected)
    {
        if (actual.isDouble() && expected.isDouble())
        {
            const double a = actual.toDouble();
            const double b = expected.toDouble();
            return std::fabs(a - b) <= 1e-12 * std::max(1.0, std::fabs(b));
        }
        return actual == expected;
    }

    // 校验 req_cli --spec 生成的 req.json 与 --form-spec 的 presets[key].raw 一致（R-011）
    bool reqMatchesPresetRaw(const QJsonObject &req, const QJsonObject &raw)
    {
        const QJsonObject rb = req.value(QStringLiteral("bridge")).toObject();
        const QJsonObject pb = raw.value(QStringLiteral("bridge")).toObject();
        if (rb.value(QStringLiteral("type")).toString() != pb.value(QStringLiteral("type")).toString())
            return false;
        const char *bridgeKeys[] = {"L", "b", "h", "E", "nu"};
        for (const char *k : bridgeKeys)
        {
            const QString key = QLatin1String(k);
            if (!presetNumberEquals(rb.value(key), pb.value(key)))
                return false;
        }

        const QJsonArray rc = req.value(QStringLiteral("cases")).toArray();
        const QJsonArray pc = raw.value(QStringLiteral("cases")).toArray();
        if (rc.size() != pc.size())
            return false;
        for (int i = 0; i < rc.size(); ++i)
        {
            const QJsonObject a = rc.at(i).toObject();
            const QJsonObject b = pc.at(i).toObject();
            if (a.value(QStringLiteral("id")).toString() != b.value(QStringLiteral("id")).toString())
                return false;
            if (a.value(QStringLiteral("kind")).toString() != b.value(QStringLiteral("kind")).toString())
                return false;
            const char *caseKeys[] = {"q", "P", "x"};
            for (const char *k : caseKeys)
            {
                const QString key = QLatin1String(k);
                const QJsonValue av = a.value(key);
                const QJsonValue bv = b.value(key);
                if (av.isUndefined() && bv.isUndefined())
                    continue;
                if (!presetNumberEquals(av, bv))
                    return false;
            }
        }

        const QJsonObject rs = req.value(QStringLiteral("solver")).toObject();
        const QJsonObject ps = raw.value(QStringLiteral("solver")).toObject();
        if (rs.value(QStringLiteral("method")).toString() != ps.value(QStringLiteral("method")).toString())
            return false;
        return presetNumberEquals(rs.value(QStringLiteral("n_points")), ps.value(QStringLiteral("n_points")));
    }

    QWidget *makePathRow(QLineEdit *edit, QPushButton *button, QWidget *parent)
    {
        auto *row = new QWidget(parent);
        auto *layout = new QHBoxLayout(row);
        layout->setContentsMargins(0, 0, 0, 0);
        layout->addWidget(edit, 1);
        layout->addWidget(button, 0);
        return row;
    }

    // 数值展示统一用工程记数（与 PostExport 结果页一致）：0.01 ≤ |v| < 1e6 定点、|v| < 1e-6 视为 0、
    // 其余大写 E 科学计数法（9.1E6 / 2.8437E7 / 8.06E-7），避免 'g' 输出 -1.667e-09、9.1e+06 这类尾缀
    QString numText(const QJsonValue &v)
    {
        if (v.isDouble())
        {
            const double d = v.toDouble();
            if (d == 0.0)
                return QStringLiteral("0");
            if (!std::isfinite(d))
                return QString::number(d);
            const double magnitude = std::fabs(d);
            if (magnitude < 1e-6)
                return QStringLiteral("0");
            if (magnitude >= 1e-2 && magnitude < 1e6)
            {
                QString fixed = QString::number(d, 'f', 6);
                while (fixed.contains(QLatin1Char('.')) && (fixed.endsWith(QLatin1Char('0')) || fixed.endsWith(QLatin1Char('.'))))
                    fixed.chop(1);
                if (fixed.endsWith(QLatin1Char('.')))
                    fixed.chop(1);
                return fixed == QStringLiteral("-0") ? QStringLiteral("0") : fixed;
            }
            // 统一给到 6 位小数再裁剪尾随 0：15625000 → 1.5625E7（而非 1.562E7）、9100000 → 9.1E6
            QString sci = QString::number(d, 'e', 6);
            const int ePos = sci.indexOf(QLatin1Char('e'));
            if (ePos < 0)
                return sci;
            QString mant = sci.left(ePos);
            if (mant.contains(QLatin1Char('.')))
            {
                while (mant.endsWith(QLatin1Char('0')))
                    mant.chop(1);
                if (mant.endsWith(QLatin1Char('.')))
                    mant.chop(1);
            }
            bool ok = false;
            const int expv = sci.mid(ePos + 1).toInt(&ok);
            if (!ok)
                return sci;
            return mant + QLatin1Char('E') + QString::number(expv);
        }
        if (v.isString())
            return v.toString();
        return QStringLiteral("—");
    }

    QLineEdit *makeFieldEdit(const QString &text, const QString &placeholder, QWidget *parent)
    {
        auto *edit = new QLineEdit(text, parent);
        edit->setPlaceholderText(placeholder);
        return edit;
    }

    QLabel *makeHintLabel(const QString &text, QWidget *parent)
    {
        auto *label = new QLabel(text, parent);
        label->setWordWrap(true);
        label->setStyleSheet(QStringLiteral("color: #52606d;"));
        return label;
    }

}

BeamBridgeMainWindow::BeamBridgeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                           QWidget *parent)
    : QMainWindow(parent), _workDir(QDir(workDir).absolutePath())
{
    setObjectName(QStringLiteral("BeamBridgePanel"));
    setWindowTitle(QStringLiteral("AppBeamBridge — 梁桥受力分析（FastCAE）"));
    resize(1180, 800);

    auto *central = new QWidget(this);
    auto *layout = new QVBoxLayout(central);
    layout->setContentsMargins(8, 6, 8, 6);
    layout->setSpacing(6);

    auto *hint = makeHintLabel(QStringLiteral("流程：参数/工况表单 → req_cli.py 校验生成 req.json → solve.py 求解 → res.json 极值表与 M/V/w/σ 曲线（post_export）"), central);
    layout->addWidget(hint);

    auto *workLabel = makeHintLabel(QStringLiteral("工作目录：%1").arg(QDir::toNativeSeparators(_workDir)), central);
    workLabel->setTextInteractionFlags(Qt::TextSelectableByMouse);
    layout->addWidget(workLabel);

    _tabs = new QTabWidget(central);

    // ============================ 页 1：参数与工况 ============================
    auto *paramPage = new QWidget(_tabs);
    auto *paramLayout = new QVBoxLayout(paramPage);
    paramLayout->setSpacing(8);

    auto *bridgeGroup = new QGroupBox(QStringLiteral("桥梁参数（字段与约束以 ui_params/form_spec.py 为准）"), paramPage);
    auto *bridgeForm = new QFormLayout(bridgeGroup);
    bridgeForm->setLabelAlignment(Qt::AlignRight);

    {
        auto *typeRow = new QWidget(bridgeGroup);
        auto *typeLayout = new QHBoxLayout(typeRow);
        typeLayout->setContentsMargins(0, 0, 0, 0);
        _bridgeType = new QComboBox(typeRow);
        _bridgeType->addItem(QStringLiteral("简支梁 simply_supported"), QStringLiteral("simply_supported"));
        _bridgeType->addItem(QStringLiteral("悬臂梁 cantilever"), QStringLiteral("cantilever"));
        _bridgeHint = makeHintLabel(QString(), typeRow);
        typeLayout->addWidget(_bridgeType, 0);
        typeLayout->addWidget(_bridgeHint, 1);
        bridgeForm->addRow(QStringLiteral("桥型"), typeRow);
        connect(_bridgeType, static_cast<void (QComboBox::*)(int)>(&QComboBox::currentIndexChanged),
                this, &BeamBridgeMainWindow::onBridgeTypeChanged);
    }

    _LEdit = makeFieldEdit(QStringLiteral("20"), QStringLiteral("如 20"), bridgeGroup);
    bridgeForm->addRow(QStringLiteral("跨径 L (m)"), _LEdit);
    _bEdit = makeFieldEdit(QStringLiteral("0.3"), QStringLiteral("如 0.3"), bridgeGroup);
    bridgeForm->addRow(QStringLiteral("截面宽 b (m)"), _bEdit);
    _hEdit = makeFieldEdit(QStringLiteral("0.8"), QStringLiteral("如 0.8"), bridgeGroup);
    bridgeForm->addRow(QStringLiteral("截面高 h (m)"), _hEdit);
    _EEdit = makeFieldEdit(QStringLiteral("30000000000"), QStringLiteral("如 3e10（30 GPa）"), bridgeGroup);
    bridgeForm->addRow(QStringLiteral("弹性模量 E (Pa)"), _EEdit);
    _nuEdit = makeFieldEdit(QStringLiteral("0.2"), QStringLiteral("可留空（0 ≤ nu < 0.5）"), bridgeGroup);
    bridgeForm->addRow(QStringLiteral("泊松比 nu"), _nuEdit);
    bridgeForm->addRow(QString(), makeHintLabel(QStringLiteral("约束：L、b、h、E > 0；0 ≤ nu < 0.5（可留空不写入）；连续梁（v1.1 预留）当前不支持，契约返回 E_UNSUPPORTED_TYPE"), bridgeGroup));
    paramLayout->addWidget(bridgeGroup);

    auto *caseGroup = new QGroupBox(QStringLiteral("荷载工况（至少 1 个；校验由 ui_params/validator.py 统一执行）"), paramPage);
    auto *caseLayout = new QVBoxLayout(caseGroup);
    _caseTable = new QTableWidget(0, 6, caseGroup);
    _caseTable->setHorizontalHeaderLabels(QStringList()
                                          << QStringLiteral("工况编号 id")
                                          << QStringLiteral("名称 name（可选）")
                                          << QStringLiteral("荷载类型 kind")
                                          << QStringLiteral("均布 q (N/m)")
                                          << QStringLiteral("集中力 P (N)")
                                          << QStringLiteral("位置 x (m)"));
    _caseTable->setSelectionBehavior(QAbstractItemView::SelectRows);
    _caseTable->setSelectionMode(QAbstractItemView::ExtendedSelection);
    _caseTable->horizontalHeader()->setSectionResizeMode(QHeaderView::Interactive);
    _caseTable->horizontalHeader()->setDefaultSectionSize(112);
    _caseTable->horizontalHeader()->setStretchLastSection(true);
    _caseTable->verticalHeader()->setVisible(false);
    _caseTable->setMinimumHeight(120);
    caseLayout->addWidget(_caseTable);

    auto *caseButtons = new QHBoxLayout();
    auto *addCaseBtn = new QPushButton(QStringLiteral("添加工况"), caseGroup);
    auto *delCaseBtn = new QPushButton(QStringLiteral("删除选中"), caseGroup);
    auto *preset1Btn = new QPushButton(QStringLiteral("示例：简支均布"), caseGroup);
    preset1Btn->setToolTip(QStringLiteral("载入示例：简支梁全跨均布（V-001）"));
    auto *preset2Btn = new QPushButton(QStringLiteral("示例：悬臂集中力"), caseGroup);
    preset2Btn->setToolTip(QStringLiteral("载入示例：悬臂梁自由端集中力（V-003）"));
    auto *importModelBtn = new QPushButton(QStringLiteral("导入模型…"), caseGroup);
    importModelBtn->setToolTip(QStringLiteral("导入梁桥几何模型文件（*.model.json / req.json）：回填桥梁参数并在 FastCAE 原生 3D 视图显示梁体"));
    caseButtons->addWidget(addCaseBtn);
    caseButtons->addWidget(delCaseBtn);
    caseButtons->addStretch(1);
    caseButtons->addWidget(importModelBtn);
    caseButtons->addWidget(preset1Btn);
    caseButtons->addWidget(preset2Btn);
    caseLayout->addLayout(caseButtons);
    caseLayout->addWidget(makeHintLabel(QStringLiteral("规则：id 为 1~16 位字母/数字/下划线/短横线且文件内唯一；uniform 仅用 q（> 0）；point 用 P（> 0）与 x（0 ≤ x ≤ L）；错误由 req_cli.py 一次列出全部问题，不生成/不覆盖 req.json"), caseGroup));
    paramLayout->addWidget(caseGroup, 1);

    auto *comboGroup = new QGroupBox(QStringLiteral("荷载组合（多工况线性叠加，可选）"), paramPage);
    auto *comboLayout = new QVBoxLayout(comboGroup);
    _comboTable = new QTableWidget(0, 3, comboGroup);
    _comboTable->setHorizontalHeaderLabels(QStringList()
                                            << QStringLiteral("组合编号 id")
                                            << QStringLiteral("名称 name（可选）")
                                            << QStringLiteral("叠加表达式（如 LC1*1.0 + LC2*1.0）"));
    _comboTable->setSelectionBehavior(QAbstractItemView::SelectRows);
    _comboTable->setSelectionMode(QAbstractItemView::ExtendedSelection);
    // 前两列按表头/内容自适应宽度（避免“名称 name（可选）”在窄列里与相邻列挤在一起），表达式列占满剩余宽度
    _comboTable->horizontalHeader()->setSectionResizeMode(QHeaderView::Interactive);
    _comboTable->horizontalHeader()->setSectionResizeMode(0, QHeaderView::ResizeToContents);
    _comboTable->horizontalHeader()->setSectionResizeMode(1, QHeaderView::ResizeToContents);
    _comboTable->horizontalHeader()->setSectionResizeMode(2, QHeaderView::Stretch);
    _comboTable->horizontalHeader()->setDefaultSectionSize(120);
    _comboTable->verticalHeader()->setVisible(false);
    _comboTable->setMinimumHeight(90);
    comboLayout->addWidget(_comboTable);

    auto *comboButtons = new QHBoxLayout();
    auto *addComboBtn = new QPushButton(QStringLiteral("添加组合"), comboGroup);
    auto *delComboBtn = new QPushButton(QStringLiteral("删除选中组合"), comboGroup);
    comboButtons->addWidget(addComboBtn);
    comboButtons->addWidget(delComboBtn);
    comboButtons->addStretch(1);
    comboLayout->addLayout(comboButtons);
    comboLayout->addWidget(makeHintLabel(QStringLiteral("规则：组合编号 1~16 位字母/数字/下划线/短横线且不可与工况编号重复；叠加表达式按 “工况编号*系数” 用 + 连接（系数缺省 1.0）。弹性小变形问题线性叠加：组合结果 = Σ 系数×工况结果，结果页/曲线页/CSV/SVG 自动追加 COMB* 组合工况（analytic 与 beam_fem 均支持）；集中力工况在组合中同样按尖角折线绘制。"), comboGroup));
    paramLayout->addWidget(comboGroup);

    auto *solverGroup = new QGroupBox(QStringLiteral("求解选项与输出路径"), paramPage);
    auto *solverForm = new QFormLayout(solverGroup);
    solverForm->setLabelAlignment(Qt::AlignRight);
    _methodCombo = new QComboBox(solverGroup);
    _methodCombo->addItem(QStringLiteral("解析解 analytic（默认，与 fixtures 一致）"), QStringLiteral("analytic"));
    _methodCombo->addItem(QStringLiteral("梁单元有限元 beam_fem"), QStringLiteral("beam_fem"));
    solverForm->addRow(QStringLiteral("求解方法"), _methodCombo);
    _nPointsEdit = makeFieldEdit(QStringLiteral("101"), QStringLiteral("5 ~ 10001 的整数"), solverGroup);
    solverForm->addRow(QStringLiteral("采样点数 n_points"), _nPointsEdit);

    _reqEdit = new QLineEdit(reqPath, solverGroup);
    auto *reqBtn = new QPushButton(QStringLiteral("浏览…"), solverGroup);
    solverForm->addRow(QStringLiteral("请求 req.json"), makePathRow(_reqEdit, reqBtn, solverGroup));
    _resEdit = new QLineEdit(resPath, solverGroup);
    auto *resBtn = new QPushButton(QStringLiteral("浏览…"), solverGroup);
    solverForm->addRow(QStringLiteral("结果 res.json"), makePathRow(_resEdit, resBtn, solverGroup));
    _outDirEdit = new QLineEdit(QStringLiteral("out/post_export"), solverGroup);
    auto *outBtn = new QPushButton(QStringLiteral("浏览…"), solverGroup);
    solverForm->addRow(QStringLiteral("后处理输出目录"), makePathRow(_outDirEdit, outBtn, solverGroup));
    paramLayout->addWidget(solverGroup);

    auto *actionRow = new QHBoxLayout();
    _validateButton = new QPushButton(QStringLiteral("校验并生成 req.json"), paramPage);
    _runButton = new QPushButton(QStringLiteral("运行主流程"), paramPage);
    _runButton->setToolTip(QStringLiteral("校验 → 求解 → 后处理 → 展示"));
    _runButton->setDefault(true);
    actionRow->addWidget(_validateButton);
    actionRow->addWidget(_runButton, 1);
    paramLayout->addLayout(actionRow);

    auto *paramScroll = new QScrollArea(_tabs);
    paramScroll->setWidgetResizable(true);
    paramScroll->setFrameShape(QFrame::NoFrame);
    paramScroll->setWidget(paramPage);
    _tabs->addTab(paramScroll, QStringLiteral("① 参数与工况"));

    // ============================ 页 2：结果展示 ============================
    auto *resultPage = new QWidget(_tabs);
    auto *resultLayout = new QVBoxLayout(resultPage);
    resultLayout->setSpacing(8);

    auto *resultTabs = new QTabWidget(resultPage);
    _resultTabs = resultTabs;
    resultTabs->setDocumentMode(true);

    // 子页 A：FastCAE FITKPlotWindow 曲线（含工况/曲线选择、摘要表、导出 CSV）
    auto *curvePage = new QWidget(resultTabs);
    auto *curveLayout = new QVBoxLayout(curvePage);
    curveLayout->setContentsMargins(4, 4, 4, 4);
    _plotWidget = new PostExport::FITKPostExportWidget(curvePage);
    _plotWidget->setMinimumHeight(260);
    _plotWidget->setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Expanding);
    curveLayout->addWidget(_plotWidget);
    resultTabs->addTab(curvePage, QStringLiteral("M / V / w / σ 曲线（FITKPlotWindow）"));

    // 子页 B：res.json 全部工况极值汇总表
    auto *tablePage = new QWidget(resultTabs);
    auto *tableLayout = new QVBoxLayout(tablePage);
    tableLayout->setContentsMargins(4, 4, 4, 4);
    _extremaTable = new QTableWidget(0, 0, tablePage);
    _extremaTable->setEditTriggers(QAbstractItemView::NoEditTriggers);
    _extremaTable->setSelectionMode(QAbstractItemView::SingleSelection);
    _extremaTable->setAlternatingRowColors(true);
    _extremaTable->horizontalHeader()->setSectionResizeMode(QHeaderView::ResizeToContents);
    _extremaTable->verticalHeader()->setDefaultSectionSize(24);
    tableLayout->addWidget(_extremaTable);
    resultTabs->addTab(tablePage, QStringLiteral("全部工况极值表"));

    resultLayout->addWidget(resultTabs, 1);
    _tabs->addTab(resultPage, QStringLiteral("② 结果展示"));

    // ============================ 页 3：运行日志 ============================
    auto *logPage = new QWidget(_tabs);
    auto *logLayout = new QVBoxLayout(logPage);
    logLayout->setContentsMargins(6, 6, 6, 6);
    _output = new QPlainTextEdit(logPage);
    _output->setReadOnly(true);
    _output->setPlaceholderText(QStringLiteral("运行日志：校验输出 / 求解摘要 / 后处理退出码与错误信息"));
    logLayout->addWidget(_output);
    _tabs->addTab(logPage, QStringLiteral("③ 运行日志"));
    layout->addWidget(_tabs, 1);

    setCentralWidget(central);
    statusBar()->showMessage(QStringLiteral("就绪"));

    connect(_runButton, &QPushButton::clicked, this, &BeamBridgeMainWindow::onRunClicked);
    connect(_validateButton, &QPushButton::clicked, this, &BeamBridgeMainWindow::onValidateOnly);
    connect(addCaseBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onAddCase);
    connect(delCaseBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onRemoveCase);
    connect(addComboBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onAddCombination);
    connect(delComboBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onRemoveCombination);
    connect(preset1Btn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onPresetSimplyUniform);
    connect(preset2Btn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onPresetCantileverTip);
    connect(importModelBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onImportModel);
    connect(reqBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseReq);
    connect(resBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseRes);
    connect(outBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseOutDir);

    // 预设数据统一从 ui_params/req_cli.py --form-spec 读取（来源 ui_params/presets.py，R-011）
    QString presetError;
    _presetsFromSpec = BeamReqBuilder::loadPresets(_workDir, &_presets, &presetError);
    if (!_presetsFromSpec)
        appendLog(QStringLiteral("提示：读取 ui_params 预设失败，回退内置示例值：%1").arg(presetError));

    // 绑定 FastCAE 数据对象 BeamData（全局数据 GDTOther+1，由 GlobalDataFactory 创建）
    if (FITKAPP != nullptr && FITKAPP->getGlobalData() != nullptr)
        _beam = FITKAPP->getGlobalData()->getData<BeamData>(AppFrame::FITKGlobalDT::GDTOther + 1);
    if (_beam != nullptr)
    {
        _beam->workDir = _workDir;
        _beam->reqPath = reqPath;
        _beam->resPath = resPath;
        _beam->outDir = _outDirEdit->text().trimmed();
        connect(_beam, &BeamData::dataChanged, this, &BeamBridgeMainWindow::onBeamDataChanged);
        connect(_beam, &BeamData::logAppended, this, &BeamBridgeMainWindow::onBeamLogAppended);
        connect(_beam, &BeamData::formUpdated, this, &BeamBridgeMainWindow::onBeamFormUpdated);
    }

    // 默认载入简支梁全跨均布示例
    applyPreset(0);
    syncFormToData();

    const QString smokeDir = qApp->property("BeamUiSmokeDir").toString();
    if (!smokeDir.isEmpty())
    {
        _silentMode = true;
        if (_beam != nullptr)
            _beam->silentMode = true;
        QTimer::singleShot(600, this, [this, smokeDir]()
        {
            runUiSmoke(smokeDir);
        });
    }

    const QString modelSmokeDir = qApp->property("BeamModelSmokeDir").toString();
    if (!modelSmokeDir.isEmpty())
    {
        _silentMode = true;
        if (_beam != nullptr)
            _beam->silentMode = true;
        QTimer::singleShot(600, this, [this, modelSmokeDir]()
        {
            runModelImportSmoke(modelSmokeDir);
        });
    }
}

void BeamBridgeMainWindow::onBridgeTypeChanged(int index)
{
    Q_UNUSED(index);
    if (_bridgeHint == nullptr || _bridgeType == nullptr)
        return;
    const QString type = _bridgeType->currentData().toString();
    if (type == QStringLiteral("cantilever"))
        _bridgeHint->setText(QStringLiteral("x=0 固端、x=L 自由端"));
    else
        _bridgeHint->setText(QStringLiteral("x=0 铰支、x=L 滚支（连续梁为 v1.1 预留，当前仅支持简支/悬臂）"));
}

BeamFormData BeamBridgeMainWindow::collectForm() const
{
    BeamFormData data;
    data.bridgeType = _bridgeType->currentData().toString();
    data.L = _LEdit->text();
    data.b = _bEdit->text();
    data.h = _hEdit->text();
    data.E = _EEdit->text();
    data.nu = _nuEdit->text();
    data.method = _methodCombo->currentData().toString();
    data.nPoints = _nPointsEdit->text();
    for (int row = 0; row < _caseTable->rowCount(); ++row)
    {
        BeamCaseForm c;
        auto textAt = [this, row](int col) -> QString
        {
            const QTableWidgetItem *item = _caseTable->item(row, col);
            return item ? item->text() : QString();
        };
        c.id = textAt(0);
        c.name = textAt(1);
        auto *kindCombo = qobject_cast<QComboBox *>(_caseTable->cellWidget(row, 2));
        c.kind = kindCombo ? kindCombo->currentData().toString() : QStringLiteral("uniform");
        c.q = textAt(3);
        c.P = textAt(4);
        c.x = textAt(5);
        data.cases.append(c);
    }
    for (int row = 0; row < _comboTable->rowCount(); ++row)
    {
        BeamCombinationForm cb;
        auto textAt = [this, row](int col) -> QString
        {
            const QTableWidgetItem *item = _comboTable->item(row, col);
            return item ? item->text() : QString();
        };
        cb.id = textAt(0);
        cb.name = textAt(1);
        cb.expr = textAt(2);
        data.combinations.append(cb);
    }
    return data;
}

void BeamBridgeMainWindow::setForm(const BeamFormData &data)
{
    const QSignalBlocker blockerType(_bridgeType);
    int typeIdx = _bridgeType->findData(data.bridgeType);
    _bridgeType->setCurrentIndex(typeIdx >= 0 ? typeIdx : 0);
    onBridgeTypeChanged(_bridgeType->currentIndex());

    _LEdit->setText(data.L);
    _bEdit->setText(data.b);
    _hEdit->setText(data.h);
    _EEdit->setText(data.E);
    _nuEdit->setText(data.nu);
    const QSignalBlocker blockerMethod(_methodCombo);
    int methodIdx = _methodCombo->findData(data.method);
    _methodCombo->setCurrentIndex(methodIdx >= 0 ? methodIdx : 0);
    _nPointsEdit->setText(data.nPoints);

    _caseTable->setRowCount(0);
    for (const BeamCaseForm &c : data.cases)
    {
        const int row = _caseTable->rowCount();
        _caseTable->insertRow(row);
        _caseTable->setItem(row, 0, new QTableWidgetItem(c.id));
        _caseTable->setItem(row, 1, new QTableWidgetItem(c.name));
        auto *kindCombo = new QComboBox(_caseTable);
        kindCombo->addItem(QStringLiteral("uniform（均布）"), QStringLiteral("uniform"));
        kindCombo->addItem(QStringLiteral("point（集中力）"), QStringLiteral("point"));
        const int kindIdx = kindCombo->findData(c.kind);
        kindCombo->setCurrentIndex(kindIdx >= 0 ? kindIdx : 0);
        _caseTable->setCellWidget(row, 2, kindCombo);
        _caseTable->setItem(row, 3, new QTableWidgetItem(c.q));
        _caseTable->setItem(row, 4, new QTableWidgetItem(c.P));
        _caseTable->setItem(row, 5, new QTableWidgetItem(c.x));
    }
    _caseTable->resizeColumnsToContents();

    _comboTable->setRowCount(0);
    for (const BeamCombinationForm &cb : data.combinations)
    {
        const int row = _comboTable->rowCount();
        _comboTable->insertRow(row);
        _comboTable->setItem(row, 0, new QTableWidgetItem(cb.id));
        _comboTable->setItem(row, 1, new QTableWidgetItem(cb.name));
        _comboTable->setItem(row, 2, new QTableWidgetItem(cb.expr));
    }
}

const BeamPreset *BeamBridgeMainWindow::presetByKey(const QString &key) const
{
    for (const BeamPreset &p : _presets)
    {
        if (p.key == key)
            return &p;
    }
    return nullptr;
}

void BeamBridgeMainWindow::applyPreset(int index)
{
    // 预设由操作器 OperBeamRun（actionBeamPresetSimply / actionBeamPresetCantilever）完成：
    // 操作器读 ui_params 预设写入数据对象 BeamData，再经 formUpdated 信号回填本面板表单。
    triggerOperator(index == 1 ? QStringLiteral("actionBeamPresetCantilever")
                               : QStringLiteral("actionBeamPresetSimply"));
}

void BeamBridgeMainWindow::onPresetSimplyUniform()
{
    triggerOperator(QStringLiteral("actionBeamPresetSimply"));
}

void BeamBridgeMainWindow::onPresetCantileverTip()
{
    triggerOperator(QStringLiteral("actionBeamPresetCantilever"));
}

void BeamBridgeMainWindow::onImportModel()
{
    importModel();
}

bool BeamBridgeMainWindow::importModel(const QString &filePath)
{
    if (_beam == nullptr)
        return false;
    _beam->silentMode = _silentMode;
    _beam->pendingImportPath = filePath;
    triggerOperator(QStringLiteral("actionBeamImportModel"));
    return _beam->lastImportOk;
}

bool BeamBridgeMainWindow::runModelImportSmoke(const QString &outDir)
{
    _silentMode = true;
    if (_beam != nullptr)
        _beam->silentMode = true;
    const QString absOut = absInWorkDir(outDir);
    QDir().mkpath(absOut);

    QJsonArray runs;
    bool allOk = true;

    // 第 1 步：导入梁桥几何模型文件（*.model.json）——几何/材料参数回填，保留当前工况，3D 显示梁体
    {
        applyPreset(0);
        const QString modelRel = QStringLiteral("fixtures/models/cantilever_beam.model.json");
        const bool importOk = importModel(modelRel);
        QApplication::processEvents();

        BeamFormData f;
        if (_beam != nullptr)
            f = _beam->form;
        const bool fieldsOk = (f.bridgeType == QStringLiteral("cantilever")
                               && f.L == QStringLiteral("20") && f.b == QStringLiteral("0.35")
                               && f.h == QStringLiteral("0.6") && f.E == QStringLiteral("30000000000")
                               && f.nu == QStringLiteral("0.2") && f.cases.size() == 1
                               && f.cases.at(0).id == QStringLiteral("LC1"));
        const bool viewOk = (_beam != nullptr) && _beam->lastViewOk;
        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_model_import.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }

        QJsonObject run;
        run.insert(QStringLiteral("step"), QStringLiteral("model_file"));
        run.insert(QStringLiteral("file"), modelRel);
        run.insert(QStringLiteral("import_ok"), importOk);
        run.insert(QStringLiteral("fields_ok"), fieldsOk);
        run.insert(QStringLiteral("view_ok"), viewOk);
        run.insert(QStringLiteral("model_name"), _beam ? _beam->modelName : QString());
        run.insert(QStringLiteral("bridge_type"), f.bridgeType);
        run.insert(QStringLiteral("L"), f.L);
        run.insert(QStringLiteral("b"), f.b);
        run.insert(QStringLiteral("h"), f.h);
        run.insert(QStringLiteral("E"), f.E);
        run.insert(QStringLiteral("nu"), f.nu);
        run.insert(QStringLiteral("case_kept"), f.cases.isEmpty() ? QString() : f.cases.at(0).id);
        run.insert(QStringLiteral("ok"), importOk && fieldsOk && viewOk);
        run.insert(QStringLiteral("screenshot"), shotPath);
        allOk = allOk && importOk && fieldsOk && viewOk;
        runs.append(run);
    }

    // 第 2 步：导入 req.json（几何 + 工况 + 求解选项）——全部回填并显示梁体
    {
        const QString reqRel = QStringLiteral("fixtures/req_simple_midpoint.json");
        const bool importOk = importModel(reqRel);
        QApplication::processEvents();

        BeamFormData f;
        if (_beam != nullptr)
            f = _beam->form;
        bool caseOk = false;
        if (f.cases.size() == 1)
        {
            const BeamCaseForm &c = f.cases.at(0);
            caseOk = (c.id == QStringLiteral("LC2") && c.kind == QStringLiteral("point")
                      && c.P == QStringLiteral("100000") && c.x == QStringLiteral("10"));
        }
        const bool fieldsOk = (f.bridgeType == QStringLiteral("simply_supported")
                               && f.L == QStringLiteral("20") && f.b == QStringLiteral("0.3")
                               && f.h == QStringLiteral("0.8") && f.E == QStringLiteral("30000000000")
                               && f.method == QStringLiteral("analytic") && f.nPoints == QStringLiteral("11")
                               && caseOk);
        const bool viewOk = (_beam != nullptr) && _beam->lastViewOk;
        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_model_import_req.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }

        QJsonObject run;
        run.insert(QStringLiteral("step"), QStringLiteral("req_json"));
        run.insert(QStringLiteral("file"), reqRel);
        run.insert(QStringLiteral("import_ok"), importOk);
        run.insert(QStringLiteral("fields_ok"), fieldsOk);
        run.insert(QStringLiteral("view_ok"), viewOk);
        run.insert(QStringLiteral("model_name"), _beam ? _beam->modelName : QString());
        run.insert(QStringLiteral("case_id"), caseOk ? f.cases.at(0).id : QString());
        run.insert(QStringLiteral("ok"), importOk && fieldsOk && viewOk);
        run.insert(QStringLiteral("screenshot"), shotPath);
        allOk = allOk && importOk && fieldsOk && viewOk;
        runs.append(run);
    }

    // 第 3 步：非法模型文件必须被拒绝、给出中文原因且不覆盖当前表单
    {
        const QString badRel = QStringLiteral("%1/bad_model.json").arg(outDir);
        const QString badAbs = absInWorkDir(badRel);
        {
            QFile bf(badAbs);
            if (bf.open(QIODevice::WriteOnly | QIODevice::Truncate))
            {
                bf.write("{\"model\":{\"type\":\"continuous\",\"L\":20,\"b\":0.3,\"h\":0.8,\"E\":30000000000}}");
                bf.close();
            }
        }
        const QString beforeType = _beam ? _beam->form.bridgeType : QString();
        const QString logBefore = _output->toPlainText();
        const bool importOk = importModel(badRel);
        QApplication::processEvents();
        const QString newLog = _output->toPlainText().mid(logBefore.size());
        const bool rejected = (!importOk) && newLog.contains(QStringLiteral("导入模型失败"))
            && newLog.contains(QStringLiteral("不支持的桥型"));
        const bool unchanged = _beam && (_beam->form.bridgeType == beforeType);
        QFile::remove(badAbs);

        QJsonObject run;
        run.insert(QStringLiteral("step"), QStringLiteral("invalid_model"));
        run.insert(QStringLiteral("file"), badRel);
        run.insert(QStringLiteral("import_ok"), importOk);
        run.insert(QStringLiteral("hint_shown"), newLog.contains(QStringLiteral("导入模型失败")));
        run.insert(QStringLiteral("form_unchanged"), unchanged);
        run.insert(QStringLiteral("ok"), rejected && unchanged);
        allOk = allOk && rejected && unchanged;
        runs.append(run);
    }

    QJsonObject report;
    report.insert(QStringLiteral("mode"), QStringLiteral("modelsmoke"));
    report.insert(QStringLiteral("ok"), allOk);
    report.insert(QStringLiteral("generated_at"), QDateTime::currentDateTime().toString(Qt::ISODate));
    report.insert(QStringLiteral("runs"), runs);
    QFile rf(QDir(absOut).absoluteFilePath(QStringLiteral("model_import_smoke_report.json")));
    if (rf.open(QIODevice::WriteOnly | QIODevice::Truncate))
    {
        rf.write(QJsonDocument(report).toJson(QJsonDocument::Indented));
        rf.close();
    }
    QApplication::exit(allOk ? 0 : 1);
    return allOk;
}

void BeamBridgeMainWindow::onAddCase()
{
    QSet<QString> used;
    int maxNum = 0;
    const QRegularExpression re(QStringLiteral("^LC(\\d+)$"));
    for (int row = 0; row < _caseTable->rowCount(); ++row)
    {
        const QTableWidgetItem *item = _caseTable->item(row, 0);
        const QString id = item ? item->text().trimmed() : QString();
        used.insert(id);
        const QRegularExpressionMatch m = re.match(id);
        if (m.hasMatch())
            maxNum = qMax(maxNum, m.captured(1).toInt());
    }
    int next = maxNum + 1;
    QString newId = QStringLiteral("LC%1").arg(next);
    while (used.contains(newId))
        newId = QStringLiteral("LC%1").arg(++next);

    const int row = _caseTable->rowCount();
    _caseTable->insertRow(row);
    _caseTable->setItem(row, 0, new QTableWidgetItem(newId));
    _caseTable->setItem(row, 1, new QTableWidgetItem(QString()));
    auto *kindCombo = new QComboBox(_caseTable);
    kindCombo->addItem(QStringLiteral("uniform（均布）"), QStringLiteral("uniform"));
    kindCombo->addItem(QStringLiteral("point（集中力）"), QStringLiteral("point"));
    _caseTable->setCellWidget(row, 2, kindCombo);
    _caseTable->setItem(row, 3, new QTableWidgetItem(QString()));
    _caseTable->setItem(row, 4, new QTableWidgetItem(QString()));
    _caseTable->setItem(row, 5, new QTableWidgetItem(QString()));
    _caseTable->selectRow(row);
    _caseTable->editItem(_caseTable->item(row, 3));
}

void BeamBridgeMainWindow::onAddCombination()
{
    QSet<QString> used;
    const QRegularExpression re(QStringLiteral("^COMB(\\d+)$"));
    int maxNum = 0;
    auto noteId = [&used, &re, &maxNum](const QString &raw)
    {
        const QString id = raw.trimmed();
        if (id.isEmpty())
            return;
        used.insert(id);
        const QRegularExpressionMatch m = re.match(id);
        if (m.hasMatch())
            maxNum = qMax(maxNum, m.captured(1).toInt());
    };
    for (int row = 0; row < _caseTable->rowCount(); ++row)
    {
        if (const QTableWidgetItem *item = _caseTable->item(row, 0))
            noteId(item->text());
    }
    for (int row = 0; row < _comboTable->rowCount(); ++row)
    {
        if (const QTableWidgetItem *item = _comboTable->item(row, 0))
            noteId(item->text());
    }
    int next = maxNum + 1;
    QString newId = QStringLiteral("COMB%1").arg(next);
    while (used.contains(newId))
        newId = QStringLiteral("COMB%1").arg(++next);

    // 预填叠加表达式：当前全部工况按系数 1.0 相加（可继续手工修改系数/删减工况）
    QStringList terms;
    for (int row = 0; row < _caseTable->rowCount(); ++row)
    {
        const QTableWidgetItem *item = _caseTable->item(row, 0);
        const QString cid = item ? item->text().trimmed() : QString();
        if (!cid.isEmpty())
            terms.append(QStringLiteral("%1*1.0").arg(cid));
    }

    const int row = _comboTable->rowCount();
    _comboTable->insertRow(row);
    _comboTable->setItem(row, 0, new QTableWidgetItem(newId));
    _comboTable->setItem(row, 1, new QTableWidgetItem(QString()));
    _comboTable->setItem(row, 2, new QTableWidgetItem(terms.join(QStringLiteral(" + "))));
    _comboTable->selectRow(row);
    _comboTable->editItem(_comboTable->item(row, 2));
}

void BeamBridgeMainWindow::onRemoveCombination()
{
    QList<int> rows;
    const QModelIndexList selected = _comboTable->selectionModel()->selectedRows();
    for (const QModelIndex &idx : selected)
        rows.append(idx.row());
    if (rows.isEmpty() && _comboTable->rowCount() > 0)
        rows.append(_comboTable->rowCount() - 1);
    std::sort(rows.begin(), rows.end());
    rows.erase(std::unique(rows.begin(), rows.end()), rows.end());
    for (int i = rows.size() - 1; i >= 0; --i)
        _comboTable->removeRow(rows.at(i));
}

void BeamBridgeMainWindow::onRemoveCase()
{
    QList<int> rows;
    const QModelIndexList selected = _caseTable->selectionModel()->selectedRows();
    for (const QModelIndex &idx : selected)
        rows.append(idx.row());
    if (rows.isEmpty() && _caseTable->rowCount() > 0)
        rows.append(_caseTable->rowCount() - 1);
    std::sort(rows.begin(), rows.end());
    rows.erase(std::unique(rows.begin(), rows.end()), rows.end());
    for (int i = rows.size() - 1; i >= 0; --i)
        _caseTable->removeRow(rows.at(i));
}

void BeamBridgeMainWindow::appendLog(const QString &text)
{
    if (_output == nullptr)
        return;
    _output->appendPlainText(text);
    _output->verticalScrollBar()->setValue(_output->verticalScrollBar()->maximum());
}

QString BeamBridgeMainWindow::absInWorkDir(const QString &path) const
{
    return BeamFlow::absInWorkDir(_workDir, path);
}

bool BeamBridgeMainWindow::runCurrentForm(bool buildOnly)
{
    return runFlow(buildOnly);
}

bool BeamBridgeMainWindow::runFlow(bool buildOnly)
{
    syncFormToData();
    triggerOperator(buildOnly ? QStringLiteral("actionBeamValidate") : QStringLiteral("actionBeamRun"));
    return _lastRunOk;
}

void BeamBridgeMainWindow::syncFormToData()
{
    if (_beam == nullptr)
        return;
    _beam->workDir = _workDir;
    _beam->form = collectForm();
    _beam->reqPath = _reqEdit->text().trimmed();
    _beam->resPath = _resEdit->text().trimmed();
    _beam->outDir = _outDirEdit->text().trimmed();
    _beam->silentMode = _silentMode;
}

void BeamBridgeMainWindow::onBeamLogAppended(const QString &text)
{
    appendLog(text);
}

void BeamBridgeMainWindow::onBeamFormUpdated()
{
    if (_beam == nullptr)
        return;
    setForm(_beam->form);
}

void BeamBridgeMainWindow::onBeamDataChanged()
{
    if (_beam == nullptr)
        return;
    _lastReq = _beam->req;
    _lastRes = _beam->res;
    _lastResRelPath = _beam->lastResRelPath;
    _lastOutRelDir = _beam->outDir;
    _lastRunOk = _beam->lastRunOk;
    _lastPostRc = _beam->lastPostRc;
    _lastSummary = _beam->lastSummary;

    statusBar()->setStyleSheet(_beam->statusError ? QStringLiteral("color:#b00020;") : QString());
    statusBar()->showMessage(_beam->statusText);
    populateResultArea();
    if (_beam->switchToResultTab && _tabs != nullptr)
        _tabs->setCurrentIndex(1);
}

bool BeamBridgeMainWindow::triggerOperator(const QString &key)
{
    Core::FITKActionOperator *op = Core::FITKOperatorRepo::getInstance()->getOperatorT<Core::FITKActionOperator>(key);
    if (op == nullptr)
    {
        appendLog(QStringLiteral("未找到操作器：%1（请确认 OperatorsModel 已加载）").arg(key));
        return false;
    }
    QAction act(key, this);
    act.setObjectName(key);
    op->setEmitter(&act);
    op->actionTriggered();
    op->setEmitter(nullptr);
    return _lastRunOk;
}

QString BeamBridgeMainWindow::caseName(const QString &caseId) const
{
    const QJsonArray cases = _lastReq.value(QStringLiteral("cases")).toArray();
    for (const QJsonValue &v : cases)
    {
        const QJsonObject obj = v.toObject();
        if (obj.value(QStringLiteral("id")).toString() == caseId)
            return obj.value(QStringLiteral("name")).toString();
    }
    const QJsonArray combos = _lastReq.value(QStringLiteral("combinations")).toArray();
    for (const QJsonValue &v : combos)
    {
        const QJsonObject obj = v.toObject();
        if (obj.value(QStringLiteral("id")).toString() != caseId)
            continue;
        const QString name = obj.value(QStringLiteral("name")).toString().trimmed();
        if (!name.isEmpty())
            return name;
        QStringList parts;
        const QJsonArray terms = obj.value(QStringLiteral("terms")).toArray();
        for (const QJsonValue &tv : terms)
        {
            const QJsonObject t = tv.toObject();
            const QString ref = t.value(QStringLiteral("case")).toString();
            if (!ref.isEmpty())
                parts.append(QStringLiteral("%1×%2").arg(ref, QString::number(t.value(QStringLiteral("factor")).toDouble(1.0), 'g', 10)));
        }
        return parts.isEmpty() ? QStringLiteral("组合叠加")
                               : QStringLiteral("组合叠加（%1）").arg(parts.join(QStringLiteral(" + ")));
    }
    return QString();
}

QString BeamBridgeMainWindow::currentResultCaseId() const
{
    return _plotWidget != nullptr ? _plotWidget->currentCaseId() : QString();
}

void BeamBridgeMainWindow::populateResultArea()
{
    const QString rowLabels[11] = {
        QStringLiteral("工况名称"),
        QStringLiteral("M_max (N·m)"),
        QStringLiteral("M_max_x (m)"),
        QStringLiteral("M_min (N·m)"),
        QStringLiteral("M_min_x (m)"),
        QStringLiteral("V_max (N)"),
        QStringLiteral("V_min (N)"),
        QStringLiteral("w_max (m)"),
        QStringLiteral("w_max_x (m)"),
        QStringLiteral("sigma_max (Pa)"),
        QStringLiteral("状态"),
    };
    const QString extKeys[9] = {
        QStringLiteral("M_max"), QStringLiteral("M_max_x"),
        QStringLiteral("M_min"), QStringLiteral("M_min_x"),
        QStringLiteral("V_max"), QStringLiteral("V_min"),
        QStringLiteral("w_max"), QStringLiteral("w_max_x"),
        QStringLiteral("sigma_max"),
    };

    const QJsonArray results = _lastRes.value(QStringLiteral("results")).toArray();
    _extremaTable->clear();
    _extremaTable->setRowCount(11);
    _extremaTable->setColumnCount(results.size());
    _extremaTable->setVerticalHeaderLabels(QStringList(rowLabels, rowLabels + 11));

    QStringList okCaseIds;
    QString previousCase = currentResultCaseId();

    for (int col = 0; col < results.size(); ++col)
    {
        const QJsonObject r = results.at(col).toObject();
        const QString cid = r.value(QStringLiteral("case_id")).toString();
        const bool ok = r.value(QStringLiteral("ok")).toBool(false);
        const QString name = caseName(cid);
        const QString header = name.isEmpty() ? cid : QStringLiteral("%1 · %2").arg(cid, name);
        _extremaTable->setHorizontalHeaderItem(col, new QTableWidgetItem(header));

        auto setCell = [this, col](int row, const QString &text)
        {
            auto *item = new QTableWidgetItem(text);
            item->setFlags(item->flags() & ~Qt::ItemIsEditable);
            _extremaTable->setItem(row, col, item);
        };
        setCell(0, name.isEmpty() ? cid : name);
        if (ok)
        {
            const QJsonObject ext = r.value(QStringLiteral("extrema")).toObject();
            for (int k = 0; k < 9; ++k)
                setCell(k + 1, numText(ext.value(extKeys[k])));
            setCell(10, QStringLiteral("成功（%1）").arg(r.value(QStringLiteral("meta")).toObject().value(QStringLiteral("solver")).toString()));
            okCaseIds.append(cid);
        }
        else
        {
            for (int k = 0; k < 9; ++k)
                setCell(k + 1, QStringLiteral("—"));
            const QJsonObject err = r.value(QStringLiteral("error")).toObject();
            setCell(10, QStringLiteral("失败：[%1] %2").arg(err.value(QStringLiteral("code")).toString(), err.value(QStringLiteral("message")).toString()));
        }
    }

    Q_UNUSED(previousCase);
    updateSvgPreview();
}

void BeamBridgeMainWindow::updateSvgPreview()
{
    if (_plotWidget == nullptr)
        return;
    if (_lastResRelPath.isEmpty())
    {
        _plotWidget->clearAll();
        _lastLoadedResStamp.clear();
        return;
    }
    const QString resAbs = absInWorkDir(_lastResRelPath);
    const QFileInfo fi(resAbs);
    if (!fi.exists())
    {
        _plotWidget->clearAll();
        _lastLoadedResStamp.clear();
        return;
    }
    // 同一路径（如 out/res.json）每次运行都会被重写：必须按 路径+mtime+大小 判断是否重载，
    // 只比路径会导致新增工况后曲线页/摘要表仍显示上一次的旧结果。
    const QString stamp = QStringLiteral("%1|%2|%3")
                              .arg(resAbs)
                              .arg(fi.lastModified().toMSecsSinceEpoch())
                              .arg(fi.size());
    if (stamp != _lastLoadedResStamp)
    {
        const QString previousCase = _plotWidget->currentCaseId();
        _plotWidget->loadResult(resAbs);
        _lastLoadedResStamp = stamp;
        if (!previousCase.isEmpty())
            _plotWidget->selectCase(previousCase);
    }
}

void BeamBridgeMainWindow::onValidateOnly()
{
    syncFormToData();
    triggerOperator(QStringLiteral("actionBeamValidate"));
}

void BeamBridgeMainWindow::onRunClicked()
{
    syncFormToData();
    triggerOperator(QStringLiteral("actionBeamRun"));
}

void BeamBridgeMainWindow::onBrowseReq()
{
    const QString start = absInWorkDir(_reqEdit->text().trimmed());
    const QString file = QFileDialog::getSaveFileName(this, QStringLiteral("选择请求文件 req.json"), start,
                                                      QStringLiteral("JSON 文件 (*.json);;所有文件 (*)"));
    if (!file.isEmpty())
        _reqEdit->setText(QDir(_workDir).relativeFilePath(file));
}

void BeamBridgeMainWindow::onBrowseRes()
{
    const QString start = absInWorkDir(_resEdit->text().trimmed());
    const QString file = QFileDialog::getSaveFileName(this, QStringLiteral("选择结果文件 res.json"), start,
                                                      QStringLiteral("JSON 文件 (*.json);;所有文件 (*)"));
    if (!file.isEmpty())
        _resEdit->setText(QDir(_workDir).relativeFilePath(file));
}

void BeamBridgeMainWindow::onBrowseOutDir()
{
    const QString start = absInWorkDir(_outDirEdit->text().trimmed());
    const QString dir = QFileDialog::getExistingDirectory(this, QStringLiteral("选择后处理输出目录"), start);
    if (!dir.isEmpty())
        _outDirEdit->setText(QDir(_workDir).relativeFilePath(dir));
}

bool BeamBridgeMainWindow::runUiSmoke(const QString &outDir)
{
    _silentMode = true;
    if (_beam != nullptr)
        _beam->silentMode = true;
    const QString absOut = absInWorkDir(outDir);
    QDir().mkpath(absOut);

    QJsonArray runs;
    bool allOk = true;
    const QString tags[2] = { QStringLiteral("simply_uniform"), QStringLiteral("cantilever_tip") };

    for (int i = 0; i < 2; ++i)
    {
        const QString tag = tags[i];
        applyPreset(i);
        const QString reqRel = QStringLiteral("%1/smoke_req_%2.json").arg(outDir, tag);
        const QString resRel = QStringLiteral("%1/smoke_res_%2.json").arg(outDir, tag);
        const QString postRel = QStringLiteral("%1/post_%2").arg(outDir, tag);
        _reqEdit->setText(reqRel);
        _resEdit->setText(resRel);
        _outDirEdit->setText(postRel);

        const bool ok = runFlow(false);
        const int postRc = _lastPostRc;
        QApplication::processEvents();

        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_%1.png").arg(tag));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }

        // R-011：预设必须来自 --form-spec，且 req_cli --spec 生成的 req.json 与 presets[key].raw 一致
        const QString presetKey = (i == 0) ? QStringLiteral("simple_uniform") : QStringLiteral("cantilever_tip");
        const BeamPreset *preset = presetByKey(presetKey);
        const bool presetMatch = _presetsFromSpec && preset != nullptr && reqMatchesPresetRaw(_lastReq, preset->raw);

        QJsonObject run;
        run.insert(QStringLiteral("preset"), tag);
        run.insert(QStringLiteral("preset_source"), _presetsFromSpec ? QStringLiteral("form-spec") : QStringLiteral("builtin"));
        run.insert(QStringLiteral("preset_match_spec"), presetMatch);
        run.insert(QStringLiteral("ok"), ok);
        run.insert(QStringLiteral("post_rc"), postRc);
        run.insert(QStringLiteral("req"), reqRel);
        run.insert(QStringLiteral("res"), resRel);
        run.insert(QStringLiteral("post_dir"), postRel);
        run.insert(QStringLiteral("screenshot"), shotPath);
        run.insert(QStringLiteral("summary"), _lastSummary);

        const QJsonArray results = _lastRes.value(QStringLiteral("results")).toArray();
        bool filesOk = !results.isEmpty();
        QJsonArray caseIds;
        for (const QJsonValue &v : results)
        {
            const QJsonObject r = v.toObject();
            if (!r.value(QStringLiteral("ok")).toBool(false))
            {
                filesOk = false;
                continue;
            }
            const QString cid = r.value(QStringLiteral("case_id")).toString();
            caseIds.append(cid);
            run.insert(QStringLiteral("case_id"), cid);
            run.insert(QStringLiteral("extrema"), r.value(QStringLiteral("extrema")).toObject());
            run.insert(QStringLiteral("solver"), r.value(QStringLiteral("meta")).toObject().value(QStringLiteral("solver")).toString());
            const QDir poDir(absInWorkDir(postRel));
            filesOk = filesOk && QFileInfo::exists(poDir.absoluteFilePath(cid + QStringLiteral(".csv")));
            const QStringList suffixes = { QStringLiteral("M"), QStringLiteral("V"), QStringLiteral("w"), QStringLiteral("sigma") };
            for (const QString &sfx : suffixes)
                filesOk = filesOk && QFileInfo::exists(poDir.absoluteFilePath(QStringLiteral("%1_%2.svg").arg(cid, sfx)));
        }
        run.insert(QStringLiteral("case_count"), caseIds.size());
        run.insert(QStringLiteral("files_ok"), filesOk);
        allOk = allOk && ok && filesOk && postRc == 0 && presetMatch;
        runs.append(run);
    }

    // 第 3 步：后处理失败场景（求解成功但 post_export 退出码非 0）必须反映到状态栏与返回值（R-010）
    {
        applyPreset(0);
        const QString pfReqRel = QStringLiteral("%1/smoke_req_post_fail.json").arg(outDir);
        const QString pfResRel = QStringLiteral("%1/smoke_res_post_fail.json").arg(outDir);
        const QString blockerRel = QStringLiteral("%1/post_fail_blocker").arg(outDir);
        const QString blockerAbs = absInWorkDir(blockerRel);
        QDir().mkpath(QFileInfo(blockerAbs).absolutePath());
        QFile::remove(blockerAbs);
        {
            QFile bf(blockerAbs);
            if (bf.open(QIODevice::WriteOnly | QIODevice::Truncate))
            {
                bf.write("blocker: outdir 指向已存在文件，post_export 无法创建目录");
                bf.close();
            }
        }
        _reqEdit->setText(pfReqRel);
        _resEdit->setText(pfResRel);
        _outDirEdit->setText(blockerRel);
        const QString logBefore = _output->toPlainText();
        const bool flowOk = runFlow(false);
        const int postRc = _lastPostRc;
        const QString newLog = _output->toPlainText().mid(logBefore.size());
        // v2.0 改进（IMP-03）：后处理失败日志必须给出“处理建议：”定位行
        const bool hintShown = newLog.contains(QStringLiteral("处理建议："))
            && newLog.contains(QStringLiteral("后处理退出码"))
            && newLog.contains(QStringLiteral("已是已存在文件"));
        QApplication::processEvents();

        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_post_fail.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }
        const QString status = statusBar()->currentMessage();
        const bool rejected = (!flowOk) && postRc != 0 && status.contains(QStringLiteral("后处理失败")) && hintShown;
        QJsonObject run;
        run.insert(QStringLiteral("preset"), QStringLiteral("post_fail"));
        run.insert(QStringLiteral("expect_post_fail"), true);
        run.insert(QStringLiteral("hint_shown"), hintShown);
        run.insert(QStringLiteral("ok"), rejected);
        run.insert(QStringLiteral("post_rc"), postRc);
        run.insert(QStringLiteral("status"), status);
        run.insert(QStringLiteral("screenshot"), shotPath);
        allOk = allOk && rejected;
        runs.append(run);
        QFile::remove(blockerAbs);
    }

    // 第 4 步：非法输入必须被 ui_params 拦截、给出中文问题清单且不写出 req.json
    {
        applyPreset(0);
        _LEdit->setText(QStringLiteral("-5"));
        _nuEdit->setText(QStringLiteral("0.6"));
        const QString badReqRel = QStringLiteral("%1/ui_should_not_exist.json").arg(outDir);
        _reqEdit->setText(badReqRel);
        _resEdit->setText(QStringLiteral("%1/ui_should_not_exist_res.json").arg(outDir));
        _outDirEdit->setText(QStringLiteral("%1/post_invalid").arg(outDir));
        QFile::remove(absInWorkDir(badReqRel));
        const QString logBefore = _output->toPlainText();
        const bool built = runFlow(true);
        // v2.0 改进（IMP-01）：校验失败日志必须给出按错误码映射的“处理建议：”行
        const QString newLog = _output->toPlainText().mid(logBefore.size());
        const bool hintShown = newLog.contains(QStringLiteral("处理建议："))
            && newLog.contains(QStringLiteral("[E_INVALID_VALUE]"));
        const bool rejected = (!built) && (!QFileInfo::exists(absInWorkDir(badReqRel))) && hintShown;
        QApplication::processEvents();
        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_invalid_input.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }
        QJsonObject run;
        run.insert(QStringLiteral("preset"), QStringLiteral("invalid_input"));
        run.insert(QStringLiteral("expect_reject"), true);
        run.insert(QStringLiteral("hint_shown"), hintShown);
        run.insert(QStringLiteral("ok"), rejected);
        run.insert(QStringLiteral("post_rc"), -1);
        run.insert(QStringLiteral("req_written"), QFileInfo::exists(absInWorkDir(badReqRel)));
        run.insert(QStringLiteral("summary"), _lastSummary);
        run.insert(QStringLiteral("screenshot"), shotPath);
        allOk = allOk && rejected;
        runs.append(run);
    }

    // 第 5 步：多工况刷新回归——先单工况（LC1）跑一次，再追加 LC2（集中力 P=1e6 N, x=2 m）
    // 重跑到同一 res.json：结果页曲线/极值表必须刷新为 2 个工况，3D 视图必须绘制 2 条挠曲线
    {
        applyPreset(0);
        const QString mcReqRel = QStringLiteral("%1/smoke_req_two_cases.json").arg(outDir);
        const QString mcResRel = QStringLiteral("%1/smoke_res_two_cases.json").arg(outDir);
        const QString mcPostRel = QStringLiteral("%1/post_two_cases").arg(outDir);
        _reqEdit->setText(mcReqRel);
        _resEdit->setText(mcResRel);
        _outDirEdit->setText(mcPostRel);

        const bool firstOk = runFlow(false);
        const int firstCurves = (_beam != nullptr) ? _beam->lastViewCurveCount : -1;
        QApplication::processEvents();

        onAddCase();
        const int row = _caseTable->rowCount() - 1;
        if (row >= 0)
        {
            if (QTableWidgetItem *idItem = _caseTable->item(row, 0))
                idItem->setText(QStringLiteral("LC2"));
            if (QTableWidgetItem *nameItem = _caseTable->item(row, 1))
                nameItem->setText(QStringLiteral("集中力"));
            auto *kindCombo = qobject_cast<QComboBox *>(_caseTable->cellWidget(row, 2));
            if (kindCombo != nullptr)
                kindCombo->setCurrentIndex(kindCombo->findData(QStringLiteral("point")));
            if (QTableWidgetItem *qItem = _caseTable->item(row, 3))
                qItem->setText(QString());
            if (QTableWidgetItem *pItem = _caseTable->item(row, 4))
                pItem->setText(QStringLiteral("1000000"));
            if (QTableWidgetItem *xItem = _caseTable->item(row, 5))
                xItem->setText(QStringLiteral("2"));
        }
        const QString logBefore = _output->toPlainText();
        const bool secondOk = runFlow(false);
        const QString newLog = _output->toPlainText().mid(logBefore.size());
        QApplication::processEvents();

        const QJsonArray results = _lastRes.value(QStringLiteral("results")).toArray();
        const bool twoResults = (results.size() == 2);
        bool bothOk = twoResults;
        double lc2Wmax = 0.0;
        for (const QJsonValue &v : results)
        {
            const QJsonObject r = v.toObject();
            bothOk = bothOk && r.value(QStringLiteral("ok")).toBool(false);
            if (r.value(QStringLiteral("case_id")).toString() == QStringLiteral("LC2"))
                lc2Wmax = r.value(QStringLiteral("extrema")).toObject().value(QStringLiteral("w_max")).toDouble();
        }
        const bool tableRefreshed = (_extremaTable != nullptr) && (_extremaTable->columnCount() == 2);
        const bool plotRefreshed = (_plotWidget != nullptr)
            && _plotWidget->selectCase(QStringLiteral("LC2"))
            && (_plotWidget->currentCaseId() == QStringLiteral("LC2"));
        const int curves = (_beam != nullptr) ? _beam->lastViewCurveCount : -1;
        const bool viewTwoCurves = (curves == 2) && newLog.contains(QStringLiteral("2 条挠曲线"));
        const bool lc2Ok = std::fabs(lc2Wmax - 0.131613) < 1e-4;   // 理论/求解 w_max≈0.1316 m（x≈8.51 m）
        const bool multiOk = firstOk && secondOk && twoResults && bothOk && tableRefreshed && plotRefreshed && viewTwoCurves && lc2Ok;

        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_two_cases.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }

        QJsonObject run;
        run.insert(QStringLiteral("preset"), QStringLiteral("two_cases_refresh"));
        run.insert(QStringLiteral("ok"), multiOk);
        run.insert(QStringLiteral("first_ok"), firstOk);
        run.insert(QStringLiteral("first_curves"), firstCurves);
        run.insert(QStringLiteral("second_ok"), secondOk);
        run.insert(QStringLiteral("case_count"), results.size());
        run.insert(QStringLiteral("both_ok"), bothOk);
        run.insert(QStringLiteral("table_refreshed"), tableRefreshed);
        run.insert(QStringLiteral("plot_refreshed"), plotRefreshed);
        run.insert(QStringLiteral("view_curves"), curves);
        run.insert(QStringLiteral("view_two_curves"), viewTwoCurves);
        run.insert(QStringLiteral("lc2_w_max"), lc2Wmax);
        run.insert(QStringLiteral("lc2_w_ok"), lc2Ok);
        run.insert(QStringLiteral("req"), mcReqRel);
        run.insert(QStringLiteral("res"), mcResRel);
        run.insert(QStringLiteral("screenshot"), shotPath);
        allOk = allOk && multiOk;
        runs.append(run);
    }

    // 第 6 步：荷载组合（多工况线性叠加）与偏置集中力绘图关键点回归——
    // LC1 简支均布（q=10000）+ LC2 偏置集中力（P=100000 N, x=7 m，不在 11 点采样网格上），
    // 添加组合 COMB1（LC1*1.0 + LC2*1.0）后运行：结果页追加 COMB1（3 列），
    // COMB1 精确极值 M_max=910000 N·m @ x=7 m、w_max≈0.0925178 m @ x≈9.65 m；
    // LC2/COMB1 的 meta.plot_points 非空（集中力处弯矩尖角、剪力图突变、极值点落在折线上）
    {
        applyPreset(0);
        const QString cbReqRel = QStringLiteral("%1/smoke_req_combination.json").arg(outDir);
        const QString cbResRel = QStringLiteral("%1/smoke_res_combination.json").arg(outDir);
        const QString cbPostRel = QStringLiteral("%1/post_combination").arg(outDir);
        _reqEdit->setText(cbReqRel);
        _resEdit->setText(cbResRel);
        _outDirEdit->setText(cbPostRel);

        onAddCase();
        const int caseRow = _caseTable->rowCount() - 1;
        if (caseRow >= 0)
        {
            if (QTableWidgetItem *idItem = _caseTable->item(caseRow, 0))
                idItem->setText(QStringLiteral("LC2"));
            if (QTableWidgetItem *nameItem = _caseTable->item(caseRow, 1))
                nameItem->setText(QStringLiteral("偏置集中力"));
            auto *kindCombo = qobject_cast<QComboBox *>(_caseTable->cellWidget(caseRow, 2));
            if (kindCombo != nullptr)
                kindCombo->setCurrentIndex(kindCombo->findData(QStringLiteral("point")));
            if (QTableWidgetItem *qItem = _caseTable->item(caseRow, 3))
                qItem->setText(QString());
            if (QTableWidgetItem *pItem = _caseTable->item(caseRow, 4))
                pItem->setText(QStringLiteral("100000"));
            if (QTableWidgetItem *xItem = _caseTable->item(caseRow, 5))
                xItem->setText(QStringLiteral("7"));
        }
        onAddCombination();
        const int comboRow = _comboTable->rowCount() - 1;
        if (comboRow >= 0)
        {
            if (QTableWidgetItem *cidItem = _comboTable->item(comboRow, 0))
                cidItem->setText(QStringLiteral("COMB1"));
            if (QTableWidgetItem *cnameItem = _comboTable->item(comboRow, 1))
                cnameItem->setText(QStringLiteral("基本组合"));
            if (QTableWidgetItem *exprItem = _comboTable->item(comboRow, 2))
                exprItem->setText(QStringLiteral("LC1*1.0 + LC2*1.0"));
        }
        const QString logBefore = _output->toPlainText();
        const bool flowOk = runFlow(false);
        const int postRc = _lastPostRc;
        const QString newLog = _output->toPlainText().mid(logBefore.size());
        QApplication::processEvents();

        const QJsonArray results = _lastRes.value(QStringLiteral("results")).toArray();
        bool comboOk = false;
        bool lc2PlotOk = false;
        bool comboPlotOk = false;
        double comboMMax = 0.0, comboMMaxX = 0.0, comboWMax = 0.0;
        int lc2PlotCount = 0, comboPlotCount = 0;
        for (const QJsonValue &v : results)
        {
            const QJsonObject r = v.toObject();
            const QString cid = r.value(QStringLiteral("case_id")).toString();
            const QJsonObject meta = r.value(QStringLiteral("meta")).toObject();
            const int ppCount = meta.value(QStringLiteral("plot_points")).toArray().size();
            if (cid == QStringLiteral("LC2"))
            {
                lc2PlotCount = ppCount;
                lc2PlotOk = r.value(QStringLiteral("ok")).toBool(false) && ppCount >= 3;
            }
            else if (cid == QStringLiteral("COMB1"))
            {
                const QJsonObject ext = r.value(QStringLiteral("extrema")).toObject();
                comboMMax = ext.value(QStringLiteral("M_max")).toDouble();
                comboMMaxX = ext.value(QStringLiteral("M_max_x")).toDouble();
                comboWMax = ext.value(QStringLiteral("w_max")).toDouble();
                comboPlotCount = ppCount;
                comboPlotOk = ppCount > 0;
                comboOk = r.value(QStringLiteral("ok")).toBool(false)
                    && meta.value(QStringLiteral("combined")).toBool(false)
                    && meta.value(QStringLiteral("solver")).toString() == QStringLiteral("superposition-v1")
                    && std::fabs(comboMMax - 910000.0) < 1e-3
                    && std::fabs(comboMMaxX - 7.0) < 1e-6
                    && std::fabs(comboWMax - 0.092517763) < 1e-6;
            }
        }
        const bool threeCols = (_extremaTable != nullptr) && (_extremaTable->columnCount() == 3);
        // 表头自适应宽度回归：前两列不小于表头文字所需宽度（修复“名称 name（可选）”与相邻列挤在一起）
        const QHeaderView *comboHdr = _comboTable != nullptr ? _comboTable->horizontalHeader() : nullptr;
        const int comboHdrNeed0 = comboHdr != nullptr ? comboHdr->sectionSizeHint(0) : 0;
        const int comboHdrNeed1 = comboHdr != nullptr ? comboHdr->sectionSizeHint(1) : 0;
        const bool comboHdrFit = comboHdr != nullptr
            && comboHdr->sectionSize(0) >= comboHdrNeed0
            && comboHdr->sectionSize(1) >= comboHdrNeed1
            && comboHdr->sectionSize(1) >= 96
            && comboHdr->sectionSize(2) >= 160;
        const bool widgetCombo = (_plotWidget != nullptr)
            && _plotWidget->selectCase(QStringLiteral("COMB1"))
            && (_plotWidget->currentCaseId() == QStringLiteral("COMB1"));
        QApplication::processEvents();
        const QString shotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_combination.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(shotPath); }
        const QDir cbPostDir(absInWorkDir(cbPostRel));
        bool comboFilesOk = QFileInfo::exists(cbPostDir.absoluteFilePath(QStringLiteral("COMB1.csv")));
        const QStringList cbSuffixes = { QStringLiteral("M"), QStringLiteral("V"), QStringLiteral("w"), QStringLiteral("sigma") };
        for (const QString &sfx : cbSuffixes)
            comboFilesOk = comboFilesOk && QFileInfo::exists(cbPostDir.absoluteFilePath(QStringLiteral("COMB1_%1.svg").arg(sfx)));
        const bool lc2Widget = (_plotWidget != nullptr) && _plotWidget->selectCase(QStringLiteral("LC2"));
        QApplication::processEvents();
        const QString lc2ShotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_lc2_point.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(lc2ShotPath); }
        // 回归：切到 LC1 的应力曲线 σ(x)（刻度 1.5E7 不再是 1.5e+07），并核对“全部工况极值表”数值均为工程记数
        const bool sigmaCurve = (_plotWidget != nullptr)
            && _plotWidget->selectCase(QStringLiteral("LC1"))
            && _plotWidget->selectCurve(QStringLiteral("sigma"));
        QApplication::processEvents();
        const QString sigmaShotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_lc1_sigma.png"));
        { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(sigmaShotPath); }
        // 全部工况极值表（tab 2）截图：极值数值应为 500000 / 0 / 0.054253 / 1.5625E7（无 e+0 / e-09）
        const bool extremaTabSwitched = (_resultTabs != nullptr) && _resultTabs->count() >= 2;
        QString extremaSample;
        if (extremaTabSwitched)
        {
            _resultTabs->setCurrentIndex(1);
            QApplication::processEvents();
            if (_extremaTable != nullptr && _extremaTable->columnCount() >= 1)
            {
                QStringList cells;
                for (int row = 1; row <= 9; ++row)
                    if (const QTableWidgetItem *it = _extremaTable->item(row, 0))
                        cells << it->text();
                extremaSample = cells.join(QStringLiteral(" | "));
            }
            const QString extremaShotPath = QDir(absOut).absoluteFilePath(QStringLiteral("gui_extrema_table.png"));
            { QWidget *top = window(); (top != nullptr ? top : this)->grab().save(extremaShotPath); }
            _resultTabs->setCurrentIndex(0);
            QApplication::processEvents();
        }
        const bool extremaTextOk = extremaSample.contains(QStringLiteral("500000"))
            && extremaSample.contains(QStringLiteral("1.5625E7"))
            && !extremaSample.contains(QStringLiteral("e+"))
            && !extremaSample.contains(QStringLiteral("e-0"))
            && !extremaSample.contains(QStringLiteral("e-9"));
        const bool multiOk = flowOk && postRc == 0 && results.size() == 3 && comboOk
            && lc2PlotOk && comboPlotOk && threeCols && comboHdrFit && widgetCombo && comboFilesOk && lc2Widget
            && sigmaCurve && extremaTextOk;

        QJsonObject run;
        run.insert(QStringLiteral("preset"), QStringLiteral("load_combination"));
        run.insert(QStringLiteral("ok"), multiOk);
        run.insert(QStringLiteral("flow_ok"), flowOk);
        run.insert(QStringLiteral("post_rc"), postRc);
        run.insert(QStringLiteral("case_count"), results.size());
        run.insert(QStringLiteral("table_three_cols"), threeCols);
        run.insert(QStringLiteral("combo_ok"), comboOk);
        run.insert(QStringLiteral("combo_header_fit"), comboHdrFit);
        QJsonArray colWidths;
        colWidths.append(comboHdrNeed0);
        colWidths.append(comboHdrNeed1);
        colWidths.append(comboHdr != nullptr ? comboHdr->sectionSize(0) : 0);
        colWidths.append(comboHdr != nullptr ? comboHdr->sectionSize(1) : 0);
        colWidths.append(comboHdr != nullptr ? comboHdr->sectionSize(2) : 0);
        run.insert(QStringLiteral("combo_col_widths"), colWidths);
        run.insert(QStringLiteral("combo_M_max"), comboMMax);
        run.insert(QStringLiteral("combo_M_max_x"), comboMMaxX);
        run.insert(QStringLiteral("combo_w_max"), comboWMax);
        run.insert(QStringLiteral("lc2_plot_points"), lc2PlotCount);
        run.insert(QStringLiteral("combo_plot_points"), comboPlotCount);
        run.insert(QStringLiteral("widget_combo_selected"), widgetCombo);
        run.insert(QStringLiteral("combo_files_ok"), comboFilesOk);
        run.insert(QStringLiteral("lc2_widget_selected"), lc2Widget);
        run.insert(QStringLiteral("sigma_curve_ok"), sigmaCurve);
        run.insert(QStringLiteral("extrema_text_ok"), extremaTextOk);
        run.insert(QStringLiteral("extrema_sample"), extremaSample);
        run.insert(QStringLiteral("screenshot_sigma"), sigmaShotPath);
        run.insert(QStringLiteral("screenshot_extrema"), QDir(absOut).absoluteFilePath(QStringLiteral("gui_extrema_table.png")));
        run.insert(QStringLiteral("log_has_combo"), newLog.contains(QStringLiteral("荷载组合")));
        run.insert(QStringLiteral("req"), cbReqRel);
        run.insert(QStringLiteral("res"), cbResRel);
        run.insert(QStringLiteral("screenshot"), shotPath);
        run.insert(QStringLiteral("screenshot_lc2"), lc2ShotPath);
        allOk = allOk && multiOk;
        runs.append(run);
    }

    QJsonObject report;
    report.insert(QStringLiteral("mode"), QStringLiteral("uismoke"));
    report.insert(QStringLiteral("ok"), allOk);
    report.insert(QStringLiteral("generated_at"), QDateTime::currentDateTime().toString(Qt::ISODate));
    report.insert(QStringLiteral("runs"), runs);
    QFile rf(QDir(absOut).absoluteFilePath(QStringLiteral("ui_smoke_report.json")));
    if (rf.open(QIODevice::WriteOnly | QIODevice::Truncate))
    {
        rf.write(QJsonDocument(report).toJson(QJsonDocument::Indented));
        rf.close();
    }
    QApplication::exit(allOk ? 0 : 1);
    return allOk;
}
