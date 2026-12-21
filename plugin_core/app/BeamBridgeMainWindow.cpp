#include "BeamBridgeMainWindow.h"
#include "BeamRunController.h"

#include <QApplication>
#include <QDir>
#include <QFileDialog>
#include <QFont>
#include <QFormLayout>
#include <QHBoxLayout>
#include <QLabel>
#include <QLineEdit>
#include <QMessageBox>
#include <QPlainTextEdit>
#include <QPushButton>
#include <QStatusBar>
#include <QVBoxLayout>
#include <QWidget>

namespace
{
    QWidget *makePathRow(QLineEdit *edit, QPushButton *button, QWidget *parent)
    {
        auto *row = new QWidget(parent);
        auto *layout = new QHBoxLayout(row);
        layout->setContentsMargins(0, 0, 0, 0);
        layout->addWidget(edit, 1);
        layout->addWidget(button, 0);
        return row;
    }
}

BeamBridgeMainWindow::BeamBridgeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                           QWidget *parent)
    : QMainWindow(parent), _workDir(workDir)
{
    setWindowTitle(QStringLiteral("AppBeamBridge — 梁桥受力分析（FastCAE 骨架）"));
    resize(980, 640);

    auto *central = new QWidget(this);
    auto *layout = new QVBoxLayout(central);
    layout->setContentsMargins(16, 16, 16, 16);
    layout->setSpacing(10);

    auto *title = new QLabel(QStringLiteral("梁桥受力分析 · AppBeamBridge 主程序骨架"), central);
    QFont titleFont = title->font();
    titleFont.setPointSize(13);
    titleFont.setBold(true);
    title->setFont(titleFont);
    layout->addWidget(title);

    auto *hint = new QLabel(QStringLiteral("主流程：读取 req.json → 调用 python model_solver/solve.py --in ... --out ... → 读取 res.json"), central);
    hint->setWordWrap(true);
    layout->addWidget(hint);

    auto *form = new QFormLayout();
    form->setLabelAlignment(Qt::AlignRight);
    auto *workLabel = new QLabel(QDir::toNativeSeparators(_workDir), central);
    workLabel->setTextInteractionFlags(Qt::TextSelectableByMouse);
    form->addRow(QStringLiteral("工作目录"), workLabel);

    _reqEdit = new QLineEdit(reqPath, central);
    auto *reqBtn = new QPushButton(QStringLiteral("浏览…"), central);
    form->addRow(QStringLiteral("请求 req.json"), makePathRow(_reqEdit, reqBtn, central));

    _resEdit = new QLineEdit(resPath, central);
    auto *resBtn = new QPushButton(QStringLiteral("浏览…"), central);
    form->addRow(QStringLiteral("结果 res.json"), makePathRow(_resEdit, resBtn, central));
    layout->addLayout(form);

    _runButton = new QPushButton(QStringLiteral("运行主流程"), central);
    layout->addWidget(_runButton);

    _output = new QPlainTextEdit(central);
    _output->setReadOnly(true);
    _output->setPlaceholderText(QStringLiteral("点击“运行主流程”后在此显示结果摘要与退出码"));
    layout->addWidget(_output, 1);

    setCentralWidget(central);
    statusBar()->showMessage(QStringLiteral("就绪"));

    connect(_runButton, &QPushButton::clicked, this, &BeamBridgeMainWindow::onRunClicked);
    connect(reqBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseReq);
    connect(resBtn, &QPushButton::clicked, this, &BeamBridgeMainWindow::onBrowseRes);
}

void BeamBridgeMainWindow::onRunClicked()
{
    const QString req = _reqEdit->text().trimmed();
    const QString res = _resEdit->text().trimmed();
    if (req.isEmpty() || res.isEmpty())
    {
        QMessageBox::warning(this, QStringLiteral("参数不完整"), QStringLiteral("请填写请求文件与结果文件路径。"));
        return;
    }

    QApplication::setOverrideCursor(Qt::WaitCursor);
    BeamRunController controller;
    const BeamRunResult result = controller.run(req, res, _workDir);
    QApplication::restoreOverrideCursor();

    _output->setPlainText(result.summary);
    if (result.ok)
    {
        statusBar()->setStyleSheet(QString());
        statusBar()->showMessage(QStringLiteral("运行成功（退出码 0，耗时 %1 ms）").arg(result.elapsedMs));
    }
    else
    {
        statusBar()->setStyleSheet(QStringLiteral("color: #b00020;"));
        statusBar()->showMessage(QStringLiteral("运行失败（退出码 %1）：%2").arg(result.exitCode).arg(result.message));
    }
}

void BeamBridgeMainWindow::onBrowseReq()
{
    const QString start = QDir(_workDir).absoluteFilePath(_reqEdit->text().trimmed());
    const QString file = QFileDialog::getOpenFileName(this, QStringLiteral("选择请求文件 req.json"), start,
                                                      QStringLiteral("JSON 文件 (*.json);;所有文件 (*)"));
    if (!file.isEmpty())
        _reqEdit->setText(QDir(_workDir).relativeFilePath(file));
}

void BeamBridgeMainWindow::onBrowseRes()
{
    const QString start = QDir(_workDir).absoluteFilePath(_resEdit->text().trimmed());
    const QString file = QFileDialog::getSaveFileName(this, QStringLiteral("选择结果文件 res.json"), start,
                                                      QStringLiteral("JSON 文件 (*.json);;所有文件 (*)"));
    if (!file.isEmpty())
        _resEdit->setText(QDir(_workDir).relativeFilePath(file));
}
