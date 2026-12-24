#include "FITKPostExportWidget.h"

#include "FITK_Kernel/FITKAppFramework/FITKAppFramework.h"
#include "FITK_Kernel/FITKAppFramework/FITKComponents.h"
#include "FITK_Kernel/FITKAppFramework/FITKMessage.h"
#include "FITK_Component/FITKPlotWindow/FITKPlotWindowsInterface.h"
#include "FITK_Component/FITKPlotWindow/FITKXYPlotWindow.h"
#include "FITK_Component/FITKPlotWindow/FITKXYPlotProperty.h"
#include "FITK_Component/FITKPlotWindow/FITKXYCurveDrawManager.h"

#include <QApplication>
#include <QComboBox>
#include <QDebug>
#include <QFile>
#include <QFileDialog>
#include <QHBoxLayout>
#include <QHeaderView>
#include <QJsonArray>
#include <QJsonObject>
#include <QJsonValue>
#include <QLabel>
#include <QPushButton>
#include <QTableWidget>
#include <QTextStream>
#include <QVBoxLayout>
#include <cmath>

namespace PostExport
{
    namespace
    {
        struct ChartStyle
        {
            QString title;
            QString yLabel;
            QString unit;
            QColor color;
        };

        ChartStyle chartStyleFor(const QString &key)
        {
            if (key == QLatin1String("M"))
                return { QStringLiteral("弯矩图 M(x)"), QStringLiteral("弯矩 M (N·m)"), QStringLiteral("N·m"), QColor("#d9480f") };
            if (key == QLatin1String("V"))
                return { QStringLiteral("剪力图 V(x)"), QStringLiteral("剪力 V (N)"), QStringLiteral("N"), QColor("#1971c2") };
            if (key == QLatin1String("w"))
                return { QStringLiteral("挠度图 w(x)"), QStringLiteral("挠度 w (m，向下为正)"), QStringLiteral("m"), QColor("#2b8a3e") };
            return { QStringLiteral("弯曲正应力图 σ(x)"), QStringLiteral("下缘应力 σ (Pa)"), QStringLiteral("Pa"), QColor("#9c36b5") };
        }

        QString csvNumber(double value)
        {
            if (value == 0.0)
                return QStringLiteral("0");
            return QString::number(value, 'g', 12);
        }

        QString positionText(double x)
        {
            return QStringLiteral("x = %1 m").arg(QString::number(x, 'f', 2));
        }

        // 工况显示标签：荷载组合（meta.combined=true）追加“组合”标识，普通工况保持原样
        QString caseSelectorLabel(const CaseData &data)
        {
            return data.isCombined() ? QStringLiteral("%1（组合叠加）").arg(data.caseId) : data.caseId;
        }

        QString caseTitleTag(const CaseData &data)
        {
            if (!data.isCombined())
                return QStringLiteral("工况 %1").arg(data.caseId);
            QStringList terms;
            const QJsonArray arr = data.meta.value(QStringLiteral("terms")).toArray();
            for (const QJsonValue &v : arr)
            {
                const QJsonObject obj = v.toObject();
                const QString cid = obj.value(QStringLiteral("case")).toString();
                const double factor = obj.value(QStringLiteral("factor")).toDouble(1.0);
                if (!cid.isEmpty())
                    terms.append(QStringLiteral("%1×%2").arg(cid, QString::number(factor, 'g', 10)));
            }
            if (terms.isEmpty())
                return QStringLiteral("组合 %1").arg(data.caseId);
            return QStringLiteral("组合 %1（%2）").arg(data.caseId, terms.join(QStringLiteral(" + ")));
        }
    }

    FITKPostExportWidget::FITKPostExportWidget(QWidget *parent)
        : QWidget(parent)
    {
        setObjectName(QStringLiteral("FITKPostExportWidget"));

        QVBoxLayout *layout = new QVBoxLayout(this);
        layout->setContentsMargins(8, 8, 8, 8);
        layout->setSpacing(6);

        QHBoxLayout *toolbar = new QHBoxLayout;
        toolbar->setSpacing(8);
        toolbar->addWidget(new QLabel(QStringLiteral("工况："), this));
        _caseSelector = new QComboBox(this);
        _caseSelector->setMinimumWidth(120);
        _caseSelector->setToolTip(QStringLiteral("选择要展示的工况"));
        toolbar->addWidget(_caseSelector);

        toolbar->addSpacing(12);
        toolbar->addWidget(new QLabel(QStringLiteral("曲线："), this));
        _curveSelector = new QComboBox(this);
        _curveSelector->addItem(QStringLiteral("弯矩 M(x)"), QStringLiteral("M"));
        _curveSelector->addItem(QStringLiteral("剪力 V(x)"), QStringLiteral("V"));
        _curveSelector->addItem(QStringLiteral("挠度 w(x)"), QStringLiteral("w"));
        _curveSelector->addItem(QStringLiteral("应力 σ(x)"), QStringLiteral("sigma"));
        toolbar->addWidget(_curveSelector);

        toolbar->addStretch(1);
        _exportButton = new QPushButton(QStringLiteral("导出 CSV..."), this);
        _exportButton->setToolTip(QStringLiteral("把当前工况导出为 CSV（列 x,M,V,w,sigma）"));
        _exportButton->setEnabled(false);
        toolbar->addWidget(_exportButton);
        layout->addLayout(toolbar);

        // 极值摘要表：列 = M_max / M_min / w_max / sigma_max
        _summaryTable = new QTableWidget(2, 4, this);
        _summaryTable->setHorizontalHeaderLabels({
            QStringLiteral("M_max (N·m)"), QStringLiteral("M_min (N·m)"),
            QStringLiteral("w_max (m)"), QStringLiteral("sigma_max (Pa)")
        });
        _summaryTable->setVerticalHeaderLabels({ QStringLiteral("数值"), QStringLiteral("位置") });
        _summaryTable->setEditTriggers(QAbstractItemView::NoEditTriggers);
        _summaryTable->setSelectionMode(QAbstractItemView::NoSelection);
        _summaryTable->setFocusPolicy(Qt::NoFocus);
        _summaryTable->horizontalHeader()->setSectionResizeMode(QHeaderView::Stretch);
        _summaryTable->verticalHeader()->setSectionResizeMode(QHeaderView::Fixed);
        _summaryTable->verticalHeader()->setDefaultSectionSize(26);
        _summaryTable->setFixedHeight(92);
        layout->addWidget(_summaryTable);

        // 中文提示条（异常/警告），默认隐藏
        _messageLabel = new QLabel(this);
        _messageLabel->setWordWrap(true);
        _messageLabel->setTextInteractionFlags(Qt::TextSelectableByMouse);
        _messageLabel->setStyleSheet(QStringLiteral(
            "QLabel { background-color: #fff4e5; color: #b54708; border: 1px solid #f5c26b;"
            " border-radius: 4px; padding: 6px 8px; }"));
        _messageLabel->hide();
        layout->addWidget(_messageLabel);

        // FastCAE FITKPlotWindow 组件：直角坐标曲线窗口
        // 全链路原生：经组件接口 FITKPlotWindowsInterface::getWidget(0) 创建（与 APPRadioss 的曲线对话框一致）
        _plotWindow = nullptr;
        if (FITKAPP != nullptr && FITKAPP->getComponents() != nullptr)
        {
            Plot::FITKPlotWindowsInterface *plotWindows = FITKAPP->getComponents()
                ->getComponentTByName<Plot::FITKPlotWindowsInterface>(QStringLiteral("FITKPlotWindowsInterface"));
            if (plotWindows != nullptr)
                _plotWindow = dynamic_cast<Plot::FITKXYPlotWindow *>(plotWindows->getWidget(0));
        }
        // 非组件环境（独立 Qt 测试等）回退为直接创建
        if (_plotWindow == nullptr)
            _plotWindow = new Plot::FITKXYPlotWindow(this);
        _plotWindow->setParent(this);
        _plotWindow->setMinimumHeight(180);
        layout->addWidget(_plotWindow, 1);

        connect(_caseSelector, QOverload<int>::of(&QComboBox::currentIndexChanged),
                this, &FITKPostExportWidget::onCaseChanged);
        connect(_curveSelector, QOverload<int>::of(&QComboBox::currentIndexChanged),
                this, &FITKPostExportWidget::onCurveChanged);
        connect(_exportButton, &QPushButton::clicked,
                this, &FITKPostExportWidget::onExportCsvClicked);

        clearAll();
    }

    FITKPostExportWidget::~FITKPostExportWidget() = default;

    void FITKPostExportWidget::showMessage(bool isError, const QString &message)
    {
        const QString line = QStringLiteral("%1%2").arg(isError ? QStringLiteral("[错误] ") : QStringLiteral("[警告] "), message);
        _messages.append(line);

        // 优先写入 FastCAE 消息系统（FITKCompMessageWidget 控制台）；
        // 非 FITKApplication 环境（例如独立 Qt 测试）退回 qWarning/qCritical，避免访问空指针。
        if (dynamic_cast<AppFrame::FITKApplication *>(QCoreApplication::instance()) != nullptr)
        {
            if (isError)
                AppFrame::FITKMessageError(line);
            else
                AppFrame::FITKMessageWarning(line);
        }
        else
        {
            if (isError)
                qCritical().noquote() << line;
            else
                qWarning().noquote() << line;
        }
    }

    void FITKPostExportWidget::clearAll()
    {
        _outcome = LoadOutcome();
        _cases.clear();
        _messages.clear();
        _currentCase = -1;
        _hasData = false;

        if (_caseSelector)
        {
            _caseSelector->blockSignals(true);
            _caseSelector->clear();
            _caseSelector->blockSignals(false);
        }
        if (_exportButton)
            _exportButton->setEnabled(false);
        if (_summaryTable)
        {
            for (int row = 0; row < _summaryTable->rowCount(); ++row)
            {
                for (int col = 0; col < _summaryTable->columnCount(); ++col)
                    _summaryTable->setItem(row, col, new QTableWidgetItem(QStringLiteral("—")));
            }
        }
        if (_messageLabel)
        {
            _messageLabel->clear();
            _messageLabel->hide();
        }
        if (_plotWindow)
        {
            if (Plot::FITKXYCurveDrawManager *manager = _plotWindow->getCurveManager())
                manager->clear();
            if (Plot::FITKXYPlotProperty *prop = _plotWindow->getPlotProperty())
            {
                prop->setTitle(QString());
                prop->setAxisName(QStringLiteral("位置 x (m)"), QStringLiteral("数值"));
            }
            _plotWindow->updataCanvas();
        }
    }

    bool FITKPostExportWidget::loadResult(const QString &resPath)
    {
        clearAll();
        _outcome = ResultLoader::loadFile(resPath);
        _cases = _outcome.cases;

        for (const QString &error : _outcome.errors)
            showMessage(true, error);
        for (const QString &warning : _outcome.warnings)
            showMessage(false, warning);

        if (!_outcome.ok || _cases.isEmpty())
        {
            QStringList lines;
            lines << _outcome.errors << _outcome.warnings;
            if (lines.isEmpty())
                lines << QStringLiteral("结果文件中没有可用的工况数据，未生成图表与 CSV。");
            _messageLabel->setText(lines.join(QStringLiteral("\n")));
            _messageLabel->show();
            return false;
        }

        _hasData = true;
        _caseSelector->blockSignals(true);
        for (const CaseData &item : _cases)
            _caseSelector->addItem(caseSelectorLabel(item));
        _caseSelector->setCurrentIndex(0);
        _caseSelector->blockSignals(false);
        _currentCase = 0;

        if (!_outcome.warnings.isEmpty())
        {
            _messageLabel->setText(QStringLiteral("提示：\n%1").arg(_outcome.warnings.join(QStringLiteral("\n"))));
            _messageLabel->show();
        }
        else
        {
            _messageLabel->hide();
        }

        _exportButton->setEnabled(true);
        refreshCurrentCase();
        return true;
    }

    QString FITKPostExportWidget::currentCaseId() const
    {
        if (_currentCase < 0 || _currentCase >= _cases.size())
            return QString();
        return _cases.at(_currentCase).caseId;
    }

    bool FITKPostExportWidget::selectCase(const QString &caseId)
    {
        for (int i = 0; i < _cases.size(); ++i)
        {
            if (_cases.at(i).caseId != caseId)
                continue;
            if (_caseSelector != nullptr)
                _caseSelector->setCurrentIndex(i);
            if (_currentCase != i)
                onCaseChanged(i);
            return true;
        }
        return false;
    }

    void FITKPostExportWidget::onCaseChanged(int index)
    {
        if (index < 0 || index >= _cases.size())
            return;
        _currentCase = index;
        refreshCurrentCase();
    }

    void FITKPostExportWidget::onCurveChanged(int /*index*/)
    {
        updatePlot();
    }

    bool FITKPostExportWidget::selectCurve(const QString &key)
    {
        if (_curveSelector == nullptr || key.isEmpty())
            return false;
        const int idx = _curveSelector->findData(key);
        if (idx < 0)
            return false;
        if (_curveSelector->currentIndex() != idx)
            _curveSelector->setCurrentIndex(idx);
        updatePlot();
        return true;
    }

    void FITKPostExportWidget::refreshCurrentCase()
    {
        updateSummaryTable();
        updatePlot();
    }

    void FITKPostExportWidget::updateSummaryTable()
    {
        if (_currentCase < 0 || _currentCase >= _cases.size())
            return;
        const CaseData &data = _cases.at(_currentCase);
        const Extrema &ext = data.extrema;
        // 摘要表数值用工程记数（0.01 ≤ |v| < 1e6 定点、|v| < 1e-6 视为 0、其余大写 E 科学计数法）：
        // 910000 / 0 / 0.054253 / 1.5625E7
        const QStringList values = {
            ResultLoader::formatEngineering(ext.M_max),
            ResultLoader::formatEngineering(ext.M_min),
            ResultLoader::formatEngineering(ext.w_max),
            ResultLoader::formatEngineering(ext.sigma_max)
        };
        const QStringList positions = {
            positionText(ext.M_max_x),
            positionText(ext.M_min_x),
            positionText(ext.w_max_x),
            positionText(ext.sigma_max_x)
                + (ext.sigma_max_x_from_res ? QString() : QStringLiteral("（采样点）"))
        };
        for (int col = 0; col < 4; ++col)
        {
            QTableWidgetItem *valueItem = new QTableWidgetItem(values.at(col));
            valueItem->setTextAlignment(Qt::AlignRight | Qt::AlignVCenter);
            _summaryTable->setItem(0, col, valueItem);

            QTableWidgetItem *positionItem = new QTableWidgetItem(positions.at(col));
            positionItem->setTextAlignment(Qt::AlignRight | Qt::AlignVCenter);
            _summaryTable->setItem(1, col, positionItem);
        }
    }

    void FITKPostExportWidget::addAnnotation(double x, double y, const QString &label, const QColor &color)
    {
        if (!_plotWindow || !_plotWindow->getCurveManager())
            return;

        QVector<double> xData;
        QVector<double> yData;
        xData.append(x);
        yData.append(y);

        Plot::FITKXYCurveDrawProp *marker = new Plot::FITKXYCurveDrawProp();
        // 顺序要求：setSymbol 会读取当前画笔颜色，因此先 setColor，再 setLineType / setSymbol
        marker->setColor(color);
        marker->setLineType(0);   // 0 = 无连线，只画极值符号
        marker->setSymbol(1);     // 1 = 圆形符号
        marker->setData(label, xData, yData);
        _plotWindow->getCurveManager()->appendGraphObj(marker);
    }

    void FITKPostExportWidget::updatePlot()
    {
        if (!_plotWindow)
            return;
        Plot::FITKXYCurveDrawManager *manager = _plotWindow->getCurveManager();
        Plot::FITKXYPlotProperty *prop = _plotWindow->getPlotProperty();
        if (manager)
            manager->clear();

        if (_currentCase < 0 || _currentCase >= _cases.size())
        {
            _plotWindow->updataCanvas();
            return;
        }

        const CaseData &data = _cases.at(_currentCase);
        const QString key = _curveSelector->currentData().toString();
        const ChartStyle style = chartStyleFor(key);
        // 绘图曲线使用原采样点 + meta.plot_points 关键点（集中力处尖角 / V 突变 / 极值点落线）；
        // 无 plot_points 时与原采样序列完全一致；导出 CSV 仍用原 x/M/V/w/sigma 数组（契约不变）
        QVector<double> curveX, curveY;
        if (!data.curveData(key, &curveX, &curveY) || curveX.isEmpty())
        {
            _plotWindow->updataCanvas();
            return;
        }

        if (prop)
        {
            prop->setTitle(QStringLiteral("%1 · %2").arg(style.title, caseTitleTag(data)));
            prop->setAxisName(QStringLiteral("位置 x (m)"), style.yLabel);
            prop->setLegendVisible(true);
            prop->setAxisMaxMajor(0, 6);
            prop->setAxisMaxMajor(2, 6);
            prop->setPlotGrid(true);
            prop->setPlotMagnifier(true);
            prop->setPlotPanner(true);
        }

        if (manager)
        {
            Plot::FITKXYCurveDrawProp *curve = new Plot::FITKXYCurveDrawProp();
            curve->setColor(style.color);
            const QString curveName = (key == QLatin1String("sigma")) ? QStringLiteral("σ(x)") : QStringLiteral("%1(x)").arg(key);
            curve->setData(curveName, curveX, curveY);
            manager->appendGraphObj(curve);

            const Extrema &ext = data.extrema;
            auto labelOf = [&style](const QString &name, double value, double x) {
                return QStringLiteral("%1 = %2 %3  @ %4")
                    .arg(name, ResultLoader::formatEngineering(value), style.unit, positionText(x));
            };

            if (key == QLatin1String("M"))
            {
                addAnnotation(ext.M_max_x, ext.M_max, labelOf(QStringLiteral("M_max"), ext.M_max, ext.M_max_x), style.color);
                if (data.hasNegativeMoment())
                    addAnnotation(ext.M_min_x, ext.M_min, labelOf(QStringLiteral("M_min"), ext.M_min, ext.M_min_x), style.color);
            }
            else if (key == QLatin1String("V"))
            {
                addAnnotation(ext.V_max_x, ext.V_max, labelOf(QStringLiteral("V_max"), ext.V_max, ext.V_max_x), style.color);
                if (std::fabs(ext.V_min - ext.V_max) > 1e-9 * qMax(1.0, std::fabs(ext.V_max)))
                    addAnnotation(ext.V_min_x, ext.V_min, labelOf(QStringLiteral("V_min"), ext.V_min, ext.V_min_x), style.color);
            }
            else if (key == QLatin1String("w"))
            {
                addAnnotation(ext.w_max_x, ext.w_max, labelOf(QStringLiteral("w_max"), ext.w_max, ext.w_max_x), style.color);
            }
            else
            {
                addAnnotation(ext.sigma_max_x, ext.sigma_max, labelOf(QStringLiteral("sigma_max"), ext.sigma_max, ext.sigma_max_x), style.color);
            }
        }

        _plotWindow->updataCanvas();
    }

    void FITKPostExportWidget::onExportCsvClicked()
    {
        if (!_hasData)
        {
            showMessage(true, QStringLiteral("当前没有可导出的工况数据，请先加载 res.json。"));
            return;
        }
        const QString defaultName = QStringLiteral("%1.csv").arg(currentCaseId());
        const QString csvPath = QFileDialog::getSaveFileName(
            this, QStringLiteral("导出 CSV"), defaultName, QStringLiteral("CSV 文件 (*.csv)"));
        if (csvPath.isEmpty())
            return;
        exportCurrentCsv(csvPath);
    }

    bool FITKPostExportWidget::exportCurrentCsv(const QString &csvPath)
    {
        if (_currentCase < 0 || _currentCase >= _cases.size())
        {
            showMessage(true, QStringLiteral("当前没有可导出的工况数据，请先加载 res.json。"));
            return false;
        }
        const CaseData &data = _cases.at(_currentCase);

        QFile file(csvPath);
        if (!file.open(QIODevice::WriteOnly | QIODevice::Text))
        {
            showMessage(true, QStringLiteral("无法写入 CSV 文件：%1（%2）。请检查输出目录是否存在写权限、文件是否被占用。")
                                   .arg(csvPath, file.errorString()));
            return false;
        }
        QTextStream out(&file);
        out.setCodec("UTF-8");
        out << "x,M,V,w,sigma\n";
        for (int i = 0; i < data.x.size(); ++i)
        {
            out << csvNumber(data.x[i]) << ','
                << csvNumber(data.M[i]) << ','
                << csvNumber(data.V[i]) << ','
                << csvNumber(data.w[i]) << ','
                << csvNumber(data.sigma[i]) << '\n';
        }
        out.flush();
        file.close();

        showMessage(false, QStringLiteral("已导出 CSV：%1（工况 %2，%3 行数据，列 x,M,V,w,sigma）。")
                               .arg(csvPath, data.caseId).arg(data.x.size()));
        emit csvExported(csvPath);
        return true;
    }
}
