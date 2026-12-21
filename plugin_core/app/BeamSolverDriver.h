#ifndef __BEAMBRIDGE_SOLVERDRIVER__
#define __BEAMBRIDGE_SOLVERDRIVER__

#include "FITK_Kernel/FITKAppFramework/FITKExecProgramDriver.h"
#include "FITK_Kernel/FITKAppFramework/FITKAbstractProgramDriver.h"

#include <QString>
#include <QStringList>

/**
 * @brief 求解器进程输入信息：固定为 model_solver/solve.py --in ... --out ...
 */
class BeamProgramInputInfo : public AppFrame::FITKProgramInputInfo
{
public:
    explicit BeamProgramInputInfo(const QStringList &args);
    QStringList args() override;

private:
    QStringList _args;
};

/**
 * @brief 梁桥求解 driver：基于 FastCAE 的 FITKExecProgramDriver 以外部进程方式调用
 *        python model_solver/solve.py --in <req.json> --out <res.json>。
 */
class BeamSolverDriver : public AppFrame::FITKExecProgramDriver
{
public:
    enum RunStatus
    {
        StatusTimeout = -2,
        StatusStartFailed = -3,
        StatusCrashed = -4
    };

    explicit BeamSolverDriver();
    ~BeamSolverDriver() override = default;

    int getProgramType() override;
    QString getProgramName() override;

    /**
     * @brief 同步执行一次求解流程
     * @return 进程退出码（>=0）；失败时返回 RunStatus 负值
     */
    int run(const QString &reqPath, const QString &resPath, const QString &workDir, int timeoutMs,
            QString *standardOutput, QString *standardError, bool *timedOut);

    static QString pythonExecutable();
};

#endif // !__BEAMBRIDGE_SOLVERDRIVER__
