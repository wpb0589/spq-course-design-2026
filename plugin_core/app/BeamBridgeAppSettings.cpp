#include "BeamBridgeAppSettings.h"

#include <QFile>
#include <QSettings>

void BeamBridgeAppSettings::read()
{
    const QString file = _appDir + "/AppBeamBridge.ini";
    QFile f(file);
    if (!f.exists())
    {
        if (f.open(QFile::WriteOnly))
        {
            f.write("");
            f.close();
        }
    }
    _settings = new QSettings(file, QSettings::IniFormat);
}
