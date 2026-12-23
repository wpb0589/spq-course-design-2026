#include "BeamSolverDriver.h"

#include <QEventLoop>
#include <QObject>
#include <QProcess>
#include <QStandardPaths>
#include <QtGlobal>
#include <QTimer>

namespace
{
    const int kStartTimeoutMs = 15000;
}

BeamProgramInputInfo::BeamProgramInputInfo(const QStringList &args)
    : _args(args)
{
}

QStringList BeamProgramInputInfo::args()
{
    return _args;
}

QString BeamSolverDriver::pythonExecutable()
{
    const QStringList candidates = { QStringLiteral("python"), QStringLiteral("python3") };
    for (const QString &name : candidates)
    {
        const QString found = QStandardPaths::findExecutable(name);
        if (!found.isEmpty())
            return found;
    }
    return QStringLiteral("python");
}

BeamSolverDriver::BeamSolverDriver()
{
    // 命令固定为 python model_solver/solve.py --in <req.json> --out <res.json>
    setExecProgram(pythonExecutable());
    // 输出由本类在进程结束后统一读取，避免 readyRead 提前消费
    enableSendMessage(false);
}

int BeamSolverDriver::getProgramType()
{
    return 1001;
}

QString BeamSolverDriver::getProgramName()
{
    return QStringLiteral("BeamBridgePythonSolver");
}

int BeamSolverDriver::run(const QString &reqPath, const QString &resPath, const QString &workDir, int timeoutMs,
                          QString *standardOutput, QString *standardError, bool *timedOut)
{
    if (standardOutput) standardOutput->clear();
    if (standardError) standardError->clear();
    if (timedOut) *timedOut = false;
    if (_process == nullptr) return StatusStartFailed;

    // 内嵌 Python37 的 PYTHONHOME 只给 FastCAE Python 控制台用，外部求解器 python 不能继承
    qunsetenv("PYTHONHOME");
    qunsetenv("PYTHONPATH");

    QStringList args;
    args << QStringLiteral("model_solver/solve.py")
         << QStringLiteral("--in") << reqPath
         << QStringLiteral("--out") << resPath;

    if (_inputInfo != nullptr)
    {
        delete _inputInfo;
        _inputInfo = nullptr;
    }
    setInputInfo(new BeamProgramInputInfo(args));
    setWorkingDirectory(workDir);

    QEventLoop loop;
    QTimer timer;
    timer.setSingleShot(true);
    bool finished = false;

    QObject::connect(this, &AppFrame::FITKAbstractProgramerDriver::sig_Finish, &loop, [&finished, &loop]()
    {
        finished = true;
        loop.quit();
    });
    QObject::connect(&timer, &QTimer::timeout, &loop, [&loop]()
    {
        loop.quit();
    });

    start();
    if (!waittingForStarted(kStartTimeoutMs))
    {
        if (standardError) *standardError = QStringLiteral("求解进程启动失败或超时（python 不可用）。");
        stop();
        return StatusStartFailed;
    }

    timer.start(timeoutMs > 0 ? timeoutMs : 120000);
    if (!finished)
        loop.exec();

    if (!finished)
    {
        stop();
        if (timedOut) *timedOut = true;
        if (standardOutput) *standardOutput = QString::fromLocal8Bit(_process->readAllStandardOutput());
        if (standardError) *standardError = QString::fromLocal8Bit(_process->readAllStandardError());
        return StatusTimeout;
    }

    if (standardOutput) *standardOutput = QString::fromLocal8Bit(_process->readAllStandardOutput());
    if (standardError) *standardError = QString::fromLocal8Bit(_process->readAllStandardError());

    if (_process->exitStatus() != QProcess::NormalExit)
        return StatusCrashed;
    return _process->exitCode();
}
