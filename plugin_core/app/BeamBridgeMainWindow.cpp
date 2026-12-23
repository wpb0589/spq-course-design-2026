#include "BeamBridgeMainWindow.h"
#include "BeamRunController.h"
#include "BeamSolverDriver.h"

#include <QAbstractItemView>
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
#include <QScrollBar>
#include <QSet>
#include <QSignalBlocker>
#include <QStandardPaths>
#include <QSplitter>
#include <QStatusBar>
#include "FITKPostExportWidget.h"
#include <QTableWidget>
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

    QString numText(const QJsonValue &v)
    {
        if (v.isDouble())
        {
            const double d = v.toDouble();
            if (d == 0.0)
                return QStringLiteral("0");
            return QString::number(d, 'g', 8);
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

    // ---- v2.0 改进项（D6）：契约错误码 -> 中文处理建议，集中维护避免提示文案散落 ----

    QString errorCodeHint(const QString &code)
    {
        if (code == QLatin1String("E_INVALID_JSON"))
            return QStringLiteral("请求/结果文件不是合法 JSON 对象，请在页面①重新校验生成 req.json 后重试");
        if (code == QLatin1String("E_MISSING_FIELD"))
            return QStringLiteral("缺少必填字段，请对照页面①的字段规则补齐后重新校验");
        if (code == QLatin1String("E_INVALID_VALUE"))
            return QStringLiteral("字段取值不符合约束（如 L/b/h/E≤0、nu 越界、q/P≤0、id 重复或非法），请按页面①规则修正");
        if (code == QLatin1String("E_INVALID_LOAD_X"))
            return QStringLiteral("集中力位置须满足 0 ≤ x ≤ L，请修正集中力荷载的 x");
        if (code == QLatin1String("E_UNSUPPORTED_TYPE"))
            return QStringLiteral("连续梁为 v1.1 预留，请选择简支梁或悬臂梁");
        if (code == QLatin1String("E_SOLVER_ERROR"))
            return QStringLiteral("求解器内部错误，请查看日志中 solve.py 的错误输出");
        if (code == QLatin1String("E_WRITE_FAILED"))
            return QStringLiteral("结果或后处理文件写出失败，请检查输出路径是否存在且目录可写");
        return QString();
    }

    // 从文本（req_cli.py 的问题清单或 solve.py 摘要）提取去重后的契约错误码
    QStringList errorCodesInText(const QString &text)
    {
        QStringList codes;
        static const QRegularExpression re(QStringLiteral("\\[(E_[A-Z_]+)\\]"));
        auto it = re.globalMatch(text);
        while (it.hasNext())
        {
            const QString code = it.next().captured(1);
            if (!code.isEmpty() && !codes.contains(code))
                codes.append(code);
        }
        return codes;
    }

    // 从 res.json 的顶层 error 与失败工况 error 提取去重后的错误码
    QStringList errorCodesInRes(const QJsonObject &res)
    {
        QStringList codes;
        auto add = [&codes](const QString &code)
        {
            if (!code.isEmpty() && !codes.contains(code))
                codes.append(code);
        };
        add(res.value(QStringLiteral("error")).toObject().value(QStringLiteral("code")).toString());
        const QJsonArray results = res.value(QStringLiteral("results")).toArray();
        for (const QJsonValue &v : results)
        {
            const QJsonObject r = v.toObject();
            if (!r.value(QStringLiteral("ok")).toBool(false))
                add(r.value(QStringLiteral("error")).toObject().value(QStringLiteral("code")).toString());
        }
        return codes;
    }

    // 组装“处理建议：...”行；无可用映射时返回空串
    QString formatErrorHints(const QStringList &codes)
    {
        QStringList hints;
        for (const QString &code : codes)
        {
            const QString hint = errorCodeHint(code);
            if (!hint.isEmpty())
                hints << QStringLiteral("[%1] %2").arg(code, hint);
        }
        if (hints.isEmpty())
            return QString();
        return QStringLiteral("处理建议：%1").arg(hints.join(QStringLiteral("；")));
    }

    // 后处理 / 导出失败时的定位建议（输出目录指向已存在文件是 -uismoke post_fail 的典型场景）
    QString postExportFailureHint(const QString &absOutDir)
    {
        const QFileInfo outInfo(absOutDir);
        if (outInfo.exists() && !outInfo.isDir())
        {
            return QStringLiteral("处理建议：输出目录 %1 已是已存在文件，请改为不存在的目录或可写目录后重试")
                .arg(QDir::toNativeSeparators(absOutDir));
        }
        return QStringLiteral("处理建议：请检查后处理输出目录 %1 是否可创建/可写，并查看 post_export 日志后重试")
            .arg(QDir::toNativeSeparators(absOutDir));
    }
}

BeamBridgeMainWindow::BeamBridgeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                           QWidget *parent)
    : QMainWindow(parent), _workDir(QDir(workDir).absolutePath())
{
    setWindowTitle(QStringLiteral("AppBeamBridge — 梁桥受力分析（FastCAE）"));
    resize(1180, 800);

    auto *central = new QWidget(this);
    auto *layout = new QVBoxLayout(central);
    layout->setContentsMargins(14, 14, 14, 14);
    layout->setSpacing(8);

    auto *title = new QLabel(QStringLiteral("梁桥受力分析 · AppBeamBridge（FastCAE 应用）"), central);
    QFont titleFont = title->font();
    titleFont.setPointSize(13);
    titleFont.setBold(true);
    title->setFont(titleFont);
    layout->addWidget(title);

    auto *hint = new QLabel(QStringLiteral("流程：参数/工况表单 → ui_params/req_cli.py 校验生成 req.json → solve.py 求解 → res.json 极值表与 M/V/w/σ 曲线（post_export）→ CSV 导出"), central);
    hint->setWordWrap(true);
    layout->addWidget(hint);

    auto *workLabel = new QLabel(QStringLiteral("工作目录：%1").arg(QDir::toNativeSeparators(_workDir)), central);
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
    _caseTable->horizontalHeader()->setStretchLastSection(true);
    _caseTable->verticalHeader()->setVisible(false);
    _caseTable->setMinimumHeight(130);
    caseLayout->addWidget(_caseTable);

    auto *caseButtons = new QHBoxLayout();
    auto *addCaseBtn = new QPushButton(QStringLiteral("添加工况"), caseGroup);
    auto *delCaseBtn = new QPushButton(QStringLiteral("删除选中工况"), caseGroup);
    auto *preset1Btn = new QPushButton(QStringLiteral("载入示例：简支梁全跨均布（V-001）"), caseGroup);
    auto *preset2Btn = new QPushButton(QStringLiteral("载入示例：悬臂梁自由端集中力（V-003）"), caseGroup);
    caseButtons->addWidget(addCaseBtn);
    caseButtons->addWidget(delCaseBtn);
    caseButtons->addStretch(1);
    caseButtons->addWidget(preset1Btn);
    caseButtons->addWidget(preset2Btn);
    caseLayout->addLayout(caseButtons);
    caseLayout->addWidget(makeHintLabel(QStringLiteral("规则：id 为 1~16 位字母/数字/下划线/短横线且文件内唯一；uniform 仅用 q（> 0）；point 用 P（> 0）与 x（0 ≤ x ≤ L）；错误由 req_cli.py 一次列出全部问题，不生成/不覆盖 req.json"), caseGroup));
    paramLayout->addWidget(caseGroup, 1);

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
    _runButton = new QPushButton(QStringLiteral("运行主流程（校验 → 求解 → 展示）"), paramPage);
    _runButton->setDefault(true);
    actionRow->addWidget(_validateButton);
    actionRow->addWidget(_runButton, 1);
    paramLayout->addLayout(actionRow);

    _tabs->addTab(paramPage, QStringLiteral("① 参数与工况"));

    // ============================ 页 2：结果展示 ============================
    auto *resultPage = new QWidget(_tabs);
    auto *resultLayout = new QVBoxLayout(resultPage);
    resultLayout->setSpacing(8);

    auto *resultTop = new QHBoxLayout();
    resultTop->addWidget(new QLabel(QStringLiteral("工况："), resultPage));
    _resultCaseCombo = new QComboBox(resultPage);
    _resultCaseCombo->setMinimumWidth(180);
    resultTop->addWidget(_resultCaseCombo);
    resultTop->addWidget(new QLabel(QStringLiteral("曲线："), resultPage));
    _curveCombo = new QComboBox(resultPage);
    _curveCombo->addItem(QStringLiteral("M(x) 弯矩"), QStringLiteral("M"));
    _curveCombo->addItem(QStringLiteral("V(x) 剪力"), QStringLiteral("V"));
    _curveCombo->addItem(QStringLiteral("w(x) 挠度（向下为正）"), QStringLiteral("w"));
    _curveCombo->addItem(QStringLiteral("σ(x) 弯曲正应力"), QStringLiteral("sigma"));
    resultTop->addWidget(_curveCombo);
    resultTop->addStretch(1);
    _exportCsvButton = new QPushButton(QStringLiteral("导出当前工况 CSV…"), resultPage);
    _exportCsvButton->setEnabled(false);
    resultTop->addWidget(_exportCsvButton);
    resultLayout->addLayout(resultTop);

    auto *splitter = new QSplitter(Qt::Horizontal, resultPage);
    _extremaTable = new QTableWidget(0, 0, splitter);
    _extremaTable->setEditTriggers(QAbstractItemView::NoEditTriggers);
    _extremaTable->setSelectionMode(QAbstractItemView::SingleSelection);
    _extremaTable->setAlternatingRowColors(true);
    _extremaTable->horizontalHeader()->setSectionResizeMode(QHeaderView::ResizeToContents);
    _extremaTable->setMinimumWidth(480);
    splitter->addWidget(_extremaTable);

    auto *plotBox = new QGroupBox(QStringLiteral("M / V / w / σ 曲线（FastCAE FITKPlotWindow 原生绘图组件）"), splitter);
    auto *plotLayout = new QVBoxLayout(plotBox);
    _plotWidget = new PostExport::FITKPostExportWidget(plotBox);
    _plotWidget->setMinimumSize(420, 300);
    _plotWidget->setSizePolicy(QSizePolicy::Expanding, QSizePolicy::Expanding);
    plotLayout->addWidget(_plotWidget);
    splitter->addWidget(plotBox);
    splitter->setStretchFactor(0, 1);
    splitter->setStretchFactor(1, 1);
    resultLayout->addWidget(splitter, 1);

    _output = new QPlainTextEdit(resultPage);
    _output->setReadOnly(true);
    _output->setMaximumHeight(170);
    _output->setPlaceholderText(QStringLiteral("运行日志：校验输出 / 求解摘要 / 后处理退出码与错误信息"));
    resultLayout->addWidget(_output);

    _tabs->addTab(resultPage, QStringLiteral("② 结果展示"));
    layout->addWidget(_tabs, 1);

    setCentralWidget(central);
    statusBar()->showMessage(QStringLiteral("就绪"));

    connect(_runButton, &QPushButton::clicked, this, &BeamBridgeMainWindow::onRunClicked);
    connect(_validateButton, &QPushButton::clicked, this, &BeamBridgeMainWindow::onValidateOnly);
    connect(addCaseBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onAddCase);
    connect(delCaseBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onRemoveCase);
    connect(preset1Btn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onPresetSimplyUniform);
    connect(preset2Btn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onPresetCantileverTip);
    connect(reqBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseReq);
    connect(resBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseRes);
    connect(outBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseOutDir);
    connect(_resultCaseCombo, static_cast<void (QComboBox::*)(int)>(&QComboBox::currentIndexChanged),
            this, &BeamBridgeMainWindow::onResultCaseChanged);
    connect(_curveCombo, static_cast<void (QComboBox::*)(int)>(&QComboBox::currentIndexChanged),
            this, &BeamBridgeMainWindow::onCurveChanged);
    connect(_exportCsvButton, &QPushButton::clicked, this, &BeamBridgeMainWindow::onExportCsv);

    // 预设数据统一从 ui_params/req_cli.py --form-spec 读取（来源 ui_params/presets.py，R-011）
    QString presetError;
    _presetsFromSpec = BeamReqBuilder::loadPresets(_workDir, &_presets, &presetError);
    if (!_presetsFromSpec)
        appendLog(QStringLiteral("提示：读取 ui_params 预设失败，回退内置示例值：%1").arg(presetError));

    // 默认载入简支梁全跨均布示例
    applyPreset(0);

    const QString smokeDir = qApp->property("BeamUiSmokeDir").toString();
    if (!smokeDir.isEmpty())
    {
        _silentMode = true;
        QTimer::singleShot(600, this, [this, smokeDir]()
        {
            runUiSmoke(smokeDir);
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
    const QString key = (index == 1) ? QStringLiteral("cantilever_tip") : QStringLiteral("simple_uniform");
    if (const BeamPreset *preset = presetByKey(key))
    {
        setForm(preset->form);
        appendLog(QStringLiteral("已载入预设（来源 ui_params/presets.py）：%1").arg(preset->title));
        return;
    }

    // 回退：--form-spec 读取失败时使用内置示例值（与 ui_params/presets.py 保持一致，修改需同步）
    BeamFormData data;
    if (index == 1)
    {
        data.bridgeType = QStringLiteral("cantilever");
        BeamCaseForm c;
        c.id = QStringLiteral("LC3");
        c.name = QStringLiteral("自由端集中力");
        c.kind = QStringLiteral("point");
        c.P = QStringLiteral("50000");
        c.x = QStringLiteral("20");
        data.cases.append(c);
        setForm(data);
        appendLog(QStringLiteral("已载入示例：悬臂梁自由端集中力 P=50 kN @ x=20 m（V-003，x=0 固端、x=L 自由端）"));
    }
    else
    {
        data.bridgeType = QStringLiteral("simply_supported");
        BeamCaseForm c;
        c.id = QStringLiteral("LC1");
        c.name = QStringLiteral("全跨均布");
        c.kind = QStringLiteral("uniform");
        c.q = QStringLiteral("10000");
        data.cases.append(c);
        setForm(data);
        appendLog(QStringLiteral("已载入示例：简支梁全跨均布 q=10 kN/m（V-001）"));
    }
}

void BeamBridgeMainWindow::onPresetSimplyUniform()
{
    applyPreset(0);
}

void BeamBridgeMainWindow::onPresetCantileverTip()
{
    applyPreset(1);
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
    if (path.isEmpty())
        return QString();
    if (QDir::isAbsolutePath(path))
        return QDir::cleanPath(path);
    return QDir(_workDir).absoluteFilePath(path);
}

int BeamBridgeMainWindow::runPostExport(const QString &resPath, const QString &outDir, const QString &caseFilter,
                                        QString *stdoutText, QString *stderrText)
{
    if (stdoutText) stdoutText->clear();
    if (stderrText) stderrText->clear();

    const QString absRes = absInWorkDir(resPath);
    const QString absOut = absInWorkDir(outDir);
    QProcess proc;
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.remove(QStringLiteral("PYTHONHOME"));   // 内嵌 Python37 的 HOME，不能传给外部 Python 3.x
    env.remove(QStringLiteral("PYTHONPATH"));
    env.insert(QStringLiteral("PYTHONIOENCODING"), QStringLiteral("utf-8"));
    env.insert(QStringLiteral("PYTHONUTF8"), QStringLiteral("1"));
    proc.setProcessEnvironment(env);
    proc.setWorkingDirectory(_workDir);
    proc.setProcessChannelMode(QProcess::SeparateChannels);

    QStringList args;
    args << QStringLiteral("post_export/post_export.py")
         << QStringLiteral("--res") << absRes
         << QStringLiteral("--outdir") << absOut;
    if (!caseFilter.isEmpty())
        args << QStringLiteral("--case") << caseFilter;

    proc.start(BeamSolverDriver::pythonExecutable(), args);
    if (!proc.waitForStarted(15000))
    {
        if (stderrText)
            *stderrText = QStringLiteral("无法启动后处理进程（python 不可用）：%1").arg(proc.errorString());
        return 3;
    }
    if (!proc.waitForFinished(120000))
    {
        proc.kill();
        proc.waitForFinished(3000);
        if (stderrText)
            *stderrText = QStringLiteral("后处理进程超时（120000 ms）");
        return 3;
    }
    if (stdoutText) *stdoutText = QString::fromUtf8(proc.readAllStandardOutput()).trimmed();
    if (stderrText) *stderrText = QString::fromUtf8(proc.readAllStandardError()).trimmed();
    if (proc.exitStatus() != QProcess::NormalExit)
        return 3;
    return proc.exitCode();
}

bool BeamBridgeMainWindow::runCurrentForm(bool buildOnly)
{
    return runFlow(buildOnly);
}

bool BeamBridgeMainWindow::runFlow(bool buildOnly)
{
    const QString reqCli = QDir(_workDir).absoluteFilePath(QStringLiteral("ui_params/req_cli.py"));
    const QString solvePy = QDir(_workDir).absoluteFilePath(QStringLiteral("model_solver/solve.py"));
    const QString postPy = QDir(_workDir).absoluteFilePath(QStringLiteral("post_export/post_export.py"));
    if (!QFileInfo::exists(reqCli) || !QFileInfo::exists(solvePy) || !QFileInfo::exists(postPy))
    {
        const QString msg = QStringLiteral("工作目录缺少 ui_params/req_cli.py、model_solver/solve.py 或 post_export/post_export.py：%1（请用 -workdir 指定仓库根目录）").arg(QDir::toNativeSeparators(_workDir));
        appendLog(msg);
        statusBar()->setStyleSheet(QStringLiteral("color:#b00020;"));
        statusBar()->showMessage(msg.left(140));
        if (!_silentMode)
            QMessageBox::warning(this, QStringLiteral("工作目录无效"), msg);
        return false;
    }

    const QString reqRel = _reqEdit->text().trimmed();
    const QString resRel = _resEdit->text().trimmed();
    if (reqRel.isEmpty() || resRel.isEmpty())
    {
        const QString msg = QStringLiteral("请填写 req.json 与 res.json 输出路径。");
        appendLog(msg);
        if (!_silentMode)
            QMessageBox::warning(this, QStringLiteral("路径不完整"), msg);
        return false;
    }

    // v2.0 改进：Python 环境预检——缺少解释器时给中文指引，不把 QProcess 英文错误直接抛给用户
    if (QStandardPaths::findExecutable(QStringLiteral("python")).isEmpty()
        && QStandardPaths::findExecutable(QStringLiteral("python3")).isEmpty())
    {
        const QString msg = QStringLiteral("未找到 Python 解释器：请安装 Python 3.9+ 并将 python 加入 PATH 后重试。");
        appendLog(msg);
        statusBar()->setStyleSheet(QStringLiteral("color:#b00020;"));
        statusBar()->showMessage(QStringLiteral("未找到 Python 解释器，请检查 PATH"));
        if (!_silentMode)
            QMessageBox::warning(this, QStringLiteral("缺少 Python 环境"), msg);
        return false;
    }
    _lastPostRc = -1;

    const BeamFormData form = collectForm();
    QApplication::setOverrideCursor(Qt::WaitCursor);

    appendLog(QString());
    appendLog(QStringLiteral("== 1/3 校验输入并生成 req.json（python ui_params/req_cli.py --spec out/ui_form.json --out %1）==").arg(reqRel));
    const BeamReqBuildResult br = BeamReqBuilder::build(form, _workDir, QStringLiteral("out/ui_form.json"), reqRel);
    if (!br.ok)
    {
        const QString detail = br.stderrText.isEmpty() ? br.message : br.stderrText;
        appendLog(detail);
        // v2.0 改进：按问题清单中的契约错误码追加中文处理建议（E_UNSUPPORTED_TYPE / E_INVALID_VALUE 等）
        const QString hint = formatErrorHints(errorCodesInText(detail));
        if (!hint.isEmpty())
            appendLog(hint);
        _lastRunOk = false;
        _lastSummary = br.message;
        QApplication::restoreOverrideCursor();
        statusBar()->setStyleSheet(QStringLiteral("color:#b00020;"));
        statusBar()->showMessage(QStringLiteral("输入校验失败（退出码 %1），未生成 req.json").arg(br.exitCode));
        if (!_silentMode)
        {
            QMessageBox::warning(this, QStringLiteral("输入校验失败"),
                                 QStringLiteral("输入未通过 ui_params 校验，未生成 req.json（请修正后重试）：\n\n%1").arg(detail));
        }
        return false;
    }
    appendLog(br.stdoutText.isEmpty() ? br.message : br.stdoutText);

    if (buildOnly)
    {
        _lastRunOk = true;
        _lastSummary = br.stdoutText.isEmpty() ? br.message : br.stdoutText;
        QApplication::restoreOverrideCursor();
        statusBar()->setStyleSheet(QString());
        statusBar()->showMessage(QStringLiteral("校验通过，已生成 %1（退出码 0）").arg(reqRel));
        return true;
    }

    appendLog(QString());
    appendLog(QStringLiteral("== 2/3 运行求解（python model_solver/solve.py --in %1 --out %2）==").arg(reqRel, resRel));
    BeamRunController controller;
    const BeamRunResult rr = controller.run(reqRel, resRel, _workDir);
    _lastReq = rr.req;
    _lastRes = rr.res;
    _lastResRelPath = resRel;
    _lastRunOk = rr.ok;
    _lastSummary = rr.summary;
    appendLog(rr.summary);
    // v2.0 改进：求解失败时按 res.json 中的契约错误码追加中文处理建议（含失败工况）
    if (!rr.ok)
    {
        const QString solveHint = formatErrorHints(errorCodesInRes(rr.res));
        if (!solveHint.isEmpty())
            appendLog(solveHint);
    }

    QString outDirRel = _outDirEdit->text().trimmed();
    if (outDirRel.isEmpty())
        outDirRel = QStringLiteral("out/post_export");
    _lastOutRelDir = outDirRel;

    if (!rr.res.isEmpty())
    {
        if (!rr.ok)
            appendLog(QStringLiteral("求解未完全成功（退出码 %1）：%2；仍尝试展示成功工况").arg(rr.exitCode).arg(rr.message));
        appendLog(QString());
        appendLog(QStringLiteral("== 3/3 后处理导出（python post_export/post_export.py --res %1 --outdir %2）==").arg(resRel, outDirRel));
        QString poOut, poErr;
        const int poRc = runPostExport(resRel, outDirRel, QString(), &poOut, &poErr);
        _lastPostRc = poRc;
        if (!poOut.isEmpty())
            appendLog(poOut);
        if (!poErr.isEmpty())
            appendLog(poErr);
        appendLog(QStringLiteral("后处理退出码: %1").arg(poRc));
        // v2.0 改进：后处理失败时给出定位建议（输出目录为已存在文件 / 不可写）
        if (poRc != 0)
            appendLog(postExportFailureHint(absInWorkDir(outDirRel)));

        populateResultArea();
        if (rr.ok && poRc == 0)
            _tabs->setCurrentIndex(1);
    }
    else
    {
        _lastReq = rr.req;
        populateResultArea();
    }

    QApplication::restoreOverrideCursor();
    // 完整流程成功 = 求解成功 且 后处理退出码为 0（R-010 / BUG-009）
    const bool postOk = rr.res.isEmpty() || (_lastPostRc == 0);
    const bool flowOk = rr.ok && postOk;
    _lastRunOk = flowOk;
    if (flowOk)
    {
        statusBar()->setStyleSheet(QString());
        statusBar()->showMessage(QStringLiteral("运行成功（退出码 0，耗时 %1 ms）").arg(rr.elapsedMs));
    }
    else if (rr.ok)
    {
        statusBar()->setStyleSheet(QStringLiteral("color:#b00020;"));
        statusBar()->showMessage(QStringLiteral("求解成功但后处理失败（退出码 %1），详见日志").arg(_lastPostRc));
    }
    else
    {
        statusBar()->setStyleSheet(QStringLiteral("color:#b00020;"));
        statusBar()->showMessage(QStringLiteral("运行失败（退出码 %1）：%2").arg(rr.exitCode).arg(rr.message.left(120)));
    }
    return flowOk;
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
    return QString();
}

QString BeamBridgeMainWindow::currentResultCaseId() const
{
    if (_resultCaseCombo == nullptr || _resultCaseCombo->currentIndex() < 0)
        return QString();
    return _resultCaseCombo->currentData().toString();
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

    // 工况下拉：仅列出成功工况，显示 id→name 映射
    {
        const QSignalBlocker blocker(_resultCaseCombo);
        _resultCaseCombo->clear();
        for (const QString &cid : okCaseIds)
        {
            const QString name = caseName(cid);
            const QString label = name.isEmpty() ? cid : QStringLiteral("%1 · %2").arg(cid, name);
            _resultCaseCombo->addItem(label, cid);
        }
        const int prevIdx = _resultCaseCombo->findData(previousCase);
        _resultCaseCombo->setCurrentIndex(prevIdx >= 0 ? prevIdx : (okCaseIds.isEmpty() ? -1 : 0));
    }
    _exportCsvButton->setEnabled(!okCaseIds.isEmpty());
    updateSvgPreview();
}

void BeamBridgeMainWindow::updateSvgPreview()
{
    if (_plotWidget == nullptr)
        return;
    if (_lastResRelPath.isEmpty())
    {
        _plotWidget->clearAll();
        _lastLoadedResAbs.clear();
        return;
    }
    const QString resAbs = absInWorkDir(_lastResRelPath);
    if (!QFileInfo::exists(resAbs))
    {
        _plotWidget->clearAll();
        _lastLoadedResAbs.clear();
        return;
    }
    if (resAbs != _lastLoadedResAbs)
    {
        _plotWidget->loadResult(resAbs);
        _lastLoadedResAbs = resAbs;
    }
}

void BeamBridgeMainWindow::onResultCaseChanged(int index)
{
    Q_UNUSED(index);
    updateSvgPreview();
}

void BeamBridgeMainWindow::onCurveChanged(int index)
{
    Q_UNUSED(index);
    updateSvgPreview();
}

void BeamBridgeMainWindow::onValidateOnly()
{
    runFlow(true);
}

void BeamBridgeMainWindow::onRunClicked()
{
    runFlow(false);
}

void BeamBridgeMainWindow::onExportCsv()
{
    const QString cid = currentResultCaseId();
    if (_lastResRelPath.isEmpty() || cid.isEmpty())
    {
        QMessageBox::warning(this, QStringLiteral("暂无可导出工况"), QStringLiteral("请先成功运行主流程并选择有效工况。"));
        return;
    }
    const QString startDir = absInWorkDir(_lastOutRelDir.isEmpty() ? QStringLiteral("out/post_export") : _lastOutRelDir);
    const QString dir = QFileDialog::getExistingDirectory(this, QStringLiteral("选择 CSV 导出目录"), startDir);
    if (dir.isEmpty())
        return;

    QApplication::setOverrideCursor(Qt::WaitCursor);
    QString out, err;
    const int rc = runPostExport(_lastResRelPath, dir, cid, &out, &err);
    QApplication::restoreOverrideCursor();
    appendLog(QString());
    appendLog(QStringLiteral("== 导出工况 %1 CSV 到 %2（退出码 %3）==").arg(cid, QDir::toNativeSeparators(dir)).arg(rc));
    if (!out.isEmpty())
        appendLog(out);
    if (!err.isEmpty())
        appendLog(err);
    const QString csv = QDir(dir).absoluteFilePath(QStringLiteral("%1.csv").arg(cid));
    if (rc == 0 && QFileInfo::exists(csv))
    {
        statusBar()->setStyleSheet(QString());
        statusBar()->showMessage(QStringLiteral("已导出 %1").arg(QDir::toNativeSeparators(csv)));
        QMessageBox::information(this, QStringLiteral("导出成功"), QStringLiteral("已导出 CSV：\n%1").arg(QDir::toNativeSeparators(csv)));
    }
    else
    {
        const QString hint = postExportFailureHint(dir);
        appendLog(hint);
        statusBar()->setStyleSheet(QStringLiteral("color:#b00020;"));
        statusBar()->showMessage(QStringLiteral("导出 CSV 失败（退出码 %1）").arg(rc));
        QMessageBox::warning(this, QStringLiteral("导出失败"),
                             QStringLiteral("%1\n\n%2").arg(err.isEmpty() ? QStringLiteral("未生成 CSV 文件，请查看日志。") : err, hint));
    }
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
