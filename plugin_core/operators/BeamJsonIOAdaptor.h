#ifndef __BEAM_JSON_IO_ADAPTOR_H__
#define __BEAM_JSON_IO_ADAPTOR_H__

#include "FITK_Kernel/FITKAdaptor/FITKAbstractIOAdaptor.h"
#include "FITK_Kernel/FITKAdaptor/FITKIOAdaptorFactory.h"

#include <QJsonObject>
#include <QString>

class BeamData;

/**
 * @brief 梁桥 JSON 文件 IO 适配器（FastCAE IO 适配器层）
 *
 * 负责 BeamData 数据对象与外存 JSON 文件（表单 out/ui_form.json、req.json、res.json）之间的转换：
 *  - adaptW()：把 payload（QJsonObject）写到 _filePath，并同步到 BeamData（target=Req 时）；
 *  - adaptR()：读取 _filePath 解析为 QJsonObject 存入 payload，并按 target 写入 BeamData.req/res。
 * 注册到 FITKIOAdaptorFactory（文件类型 BEAMJSON，数据类 BeamData），
 * 使用方式：FITKIOADAPTORFACTORY->createT<BeamJsonIOAdaptor>("BEAMJSON", "BeamData")。
 */
class BeamJsonIOAdaptor : public Adaptor::FITKAbstractIOAdaptor
{
public:
    enum Target
    {
        TargetReq = 0,  ///< req.json
        TargetRes = 1,  ///< res.json
        TargetRaw = 2,  ///< 原始表单 JSON（out/ui_form.json）
    };

    explicit BeamJsonIOAdaptor() = default;
    ~BeamJsonIOAdaptor() override = default;

    QString getAdaptorClass() override;
    Adaptor::FITKAdaptorType getAdaptorType() override;

    void setFilePath(const QString &path) { _filePath = path; }
    QString filePath() const { return _filePath; }
    void setTarget(int target) { _target = target; }
    int target() const { return _target; }
    void setPayload(const QJsonObject &obj) { _payload = obj; }
    QJsonObject payload() const { return _payload; }
    QString lastError() const { return _lastError; }

    /** 读 JSON 文件 -> payload（并按 target 写入 BeamData） */
    bool adaptR() override;
    /** payload -> 写 JSON 文件（并按 target 同步 BeamData） */
    bool adaptW() override;

private:
    QString _filePath;
    int _target = TargetReq;
    QJsonObject _payload;
    QString _lastError;
};

// 注册到 IO 适配器工厂：文件类型 BEAMJSON，数据类 BeamData
Register2FITKIOAdaptorFactory(BEAMJSON, BeamData, BeamJsonIOAdaptor);

#endif // !__BEAM_JSON_IO_ADAPTOR_H__
