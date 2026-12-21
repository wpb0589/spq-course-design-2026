#include "CommandLineHandler.h"
#include "BeamRunController.h"

#include <QCoreApplication>
#include <QStringList>

void CommandLineHandler::exec()
{
    AppFrame::FITKCommandLineHandler::exec();
    if (!this->isNoGUI())
        return;

    _ranNoGui = true;
    const QStringList args = QCoreApplication::arguments();
    const QString workDir = BeamRunController::resolveWorkDir(args, QCoreApplication::applicationDirPath());
    const QString reqPath = BeamRunController::optionValue(args, QStringLiteral("in"), QStringLiteral("fixtures/req_simple_uniform.json"));
    const QString resPath = BeamRunController::optionValue(args, QStringLiteral("out"), QStringLiteral("out/res.json"));

    BeamRunController controller;
    const BeamRunResult result = controller.run(reqPath, resPath, workDir);
    _exitCode = result.exitCode;
    if (result.ok)
    {
        BeamRunController::writeStdout(result.summary + QLatin1Char('\n'));
    }
    else
    {
        BeamRunController::writeStderr(result.summary + QLatin1Char('\n'));
    }
}
