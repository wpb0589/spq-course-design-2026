#include "BeamJsonIOAdaptor.h"
#include "BeamData.h"

#include <QDir>
#include <QFile>
#include <QFileInfo>
#include <QJsonDocument>
#include <QJsonParseError>

QString BeamJsonIOAdaptor::getAdaptorClass()
{
    return QStringLiteral("BeamData");
}

Adaptor::FITKAdaptorType BeamJsonIOAdaptor::getAdaptorType()
{
    return Adaptor::FITKAdaptorType::AdaTIO;
}

bool BeamJsonIOAdaptor::adaptR()
{
    _lastError.clear();
    if (_filePath.isEmpty())
    {
        _lastError = QStringLiteral("未设置 JSON 文件路径");
        return false;
    }
    QFile file(_filePath);
    if (!file.exists())
    {
        _lastError = QStringLiteral("文件不存在: %1").arg(QDir::toNativeSeparators(_filePath));
        return false;
    }
    if (!file.open(QIODevice::ReadOnly))
    {
        _lastError = QStringLiteral("无法读取文件: %1（%2）").arg(QDir::toNativeSeparators(_filePath), file.errorString());
        return false;
    }
    const QByteArray bytes = file.readAll();
    file.close();

    QJsonParseError err;
    const QJsonDocument doc = QJsonDocument::fromJson(bytes, &err);
    if (err.error != QJsonParseError::NoError || !doc.isObject())
    {
        _lastError = QStringLiteral("JSON 解析失败: %1")
                         .arg(err.error != QJsonParseError::NoError ? err.errorString() : QStringLiteral("顶层不是 JSON 对象"));
        return false;
    }
    _payload = doc.object();

    if (BeamData *beam = getDataObjectAs<BeamData>())
    {
        if (_target == TargetReq)
            beam->req = _payload;
        else if (_target == TargetRes)
            beam->res = _payload;
    }
    return true;
}

bool BeamJsonIOAdaptor::adaptW()
{
    _lastError.clear();
    if (_filePath.isEmpty())
    {
        _lastError = QStringLiteral("未设置 JSON 文件路径");
        return false;
    }
    const QString parent = QFileInfo(_filePath).absolutePath();
    if (!parent.isEmpty() && !QDir().mkpath(parent))
    {
        _lastError = QStringLiteral("无法创建输出目录: %1").arg(QDir::toNativeSeparators(parent));
        return false;
    }
    QFile file(_filePath);
    if (!file.open(QIODevice::WriteOnly | QIODevice::Truncate))
    {
        _lastError = QStringLiteral("无法写入文件: %1（%2）").arg(QDir::toNativeSeparators(_filePath), file.errorString());
        return false;
    }
    file.write(QJsonDocument(_payload).toJson(QJsonDocument::Indented));
    file.close();

    if (BeamData *beam = getDataObjectAs<BeamData>())
    {
        if (_target == TargetReq)
            beam->req = _payload;
        else if (_target == TargetRes)
            beam->res = _payload;
    }
    return true;
}
