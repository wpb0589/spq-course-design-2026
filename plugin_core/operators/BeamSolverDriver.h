#ifndef __BEAMBRIDGE_SOLVERDRIVER__
#define __BEAMBRIDGE_SOLVERDRIVER__

#include "FITK_Kernel/FITKAppFramework/FITKExecProgramDriver.h"
#include "FITK_Kernel/FITKAppFramework/FITKAbstractProgramDriver.h"
#include "FITK_Kernel/FITKAppFramework/FITKProgramDriverFactory.h"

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
 *
 * 通过 Register2FITKProgramDriverFactory 注册到 FITKProgramDriverFactory（类型 1001，
 * 名称 BeamSolverDriver），由 FITKProgramTaskManager::createProgram 统一创建与管理。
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

    /** 程序类型（注册到 FITKProgramDriverFactory 的 type） */
    static const int ProgramType = 1001;
    /** 程序名称（注册到 FITKProgramDriverFactory 的名称） */
    static const char *ProgramName;

    explicit BeamSolverDriver();
    ~BeamSolverDriver() override = default;

    int getProgramType() override;
    QString getProgramName() override;

    /**
     * @brief 同步执行一次求解流程（启动参数由 setInputInfo 设置，工作目录由 setWorkingDirectory 设置）
     * @return 进程退出码（>=0）；失败时返回 RunStatus 负值
     */
    int run(int timeoutMs, QString *standardOutput, QString *standardError, bool *timedOut);

    static QString pythonExecutable();
};

// 注册到 FastCAE 第三方程序驱动工厂：type=1001，driverName=BeamSolverDriver
Register2FITKProgramDriverFactory(1001, BeamSolverDriver, BeamSolverDriver);

#endif // !__BEAMBRIDGE_SOLVERDRIVER__
