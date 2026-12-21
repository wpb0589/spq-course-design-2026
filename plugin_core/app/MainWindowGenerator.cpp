#include "MainWindowGenerator.h"
#include "BeamBridgeMainWindow.h"

#include <QCoreApplication>
#include <QVariant>
#include <QWidget>

MainWindowGenerator::MainWindowGenerator()
{
}

QWidget *MainWindowGenerator::genMainWindow()
{
    const QString workDir = qApp->property("BeamWorkDir").toString();
    const QString reqPath = qApp->property("BeamReqPath").toString();
    const QString resPath = qApp->property("BeamResPath").toString();
    return new BeamBridgeMainWindow(workDir, reqPath, resPath);
}

bool MainWindowGenerator::showPreSettingPage()
{
    return true;
}

QString MainWindowGenerator::getQssStyle()
{
    return QString();
}
