#ifndef __BEAMBRIDGE_MAINWINDOW__
#define __BEAMBRIDGE_MAINWINDOW__

#include <QMainWindow>

class QLineEdit;
class QPlainTextEdit;
class QPushButton;

/**
 * @brief AppBeamBridge 骨架主窗口：提供 req/res 路径与“运行主流程”按钮，展示求解摘要
 */
class BeamBridgeMainWindow : public QMainWindow
{
    Q_OBJECT
public:
    explicit BeamBridgeMainWindow(const QString &workDir, const QString &reqPath, const QString &resPath,
                                  QWidget *parent = nullptr);
    ~BeamBridgeMainWindow() override = default;

private slots:
    void onRunClicked();
    void onBrowseReq();
    void onBrowseRes();

private:
    QString _workDir;
    QLineEdit *_reqEdit = nullptr;
    QLineEdit *_resEdit = nullptr;
    QPlainTextEdit *_output = nullptr;
    QPushButton *_runButton = nullptr;
};

#endif // !__BEAMBRIDGE_MAINWINDOW__
