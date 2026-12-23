#ifndef __BEAMBRIDGE_RUNCONTROLLER__
#define __BEAMBRIDGE_RUNCONTROLLER__

#include "OperatorsModelAPI.h"

#include <QJsonObject>
#include <QString>
#include <QStringList>

/**
 * @brief 主流程执行结果
 */
struct BeamRunResult
{
    bool ok = false;
    int exitCode = 3;          ///< 0 成功；2 输入校验/工况失败；3 运行/读写异常
    int solverExitCode = -1;   ///< 外部求解进程退出码（负值为驱动层错误）
    QString message;           ///< 一句话结论/错误说明
    QString summary;           ///< 面向界面与 -nogui 的多行可读摘要
    QString solverOutput;
    QString solverError;
    QString workDir;
    QString reqPath;
    QString resPath;
    QJsonObject req;
    QJsonObject res;
    qint64 elapsedMs = 0;
};

/**
 * @brief 主流程控制器：读 req.json -> 调 python model_solver/solve.py --in ... --out ... -> 读 res.json
 */
class OperatorsModelAPI BeamRunController
{
public:
    explicit BeamRunController(int timeoutMs = 120000);

    BeamRunResult run(const QString &reqPath, const QString &resPath, const QString &workDir);

    /**
     * @brief 读取命令行选项（支持 -in value / --in=value，忽略前导 '-'，大小写不敏感）
     */
    static QString optionValue(const QStringList &args, const QString &name, const QString &defaultValue);

    /**
     * @brief 解析仓库根目录：-workdir 参数 > 环境变量 BEAMBRIDGE_WORKDIR > 当前目录向上查找 > 程序目录向上查找
     */
    static QString resolveWorkDir(const QStringList &args, const QString &appDirPath);

    static void writeStdout(const QString &text);
    static void writeStderr(const QString &text);

private:
    int _timeoutMs = 120000;
};

#endif // !__BEAMBRIDGE_RUNCONTROLLER__
