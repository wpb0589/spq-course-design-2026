#include "OperBeamRun.h"

#include "BeamData.h"
#include "BeamFlowSupport.h"
#include "BeamJsonIOAdaptor.h"
#include "BeamReqBuilder.h"
#include "BeamRunController.h"
#include "BeamSolverDriver.h"
#include "BeamViewAdaptor.h"

#include "FITK_Kernel/FITKAppFramework/FITKAppFramework.h"
#include "FITK_Kernel/FITKAppFramework/FITKGlobalData.h"
#include "FITK_Kernel/FITKAdaptor/FITKIOAdaptorFactory.h"
#include "FITK_Kernel/FITKAdaptor/FITKViewAdaptorFactory.h"

#include <QApplication>
#include <QDir>
#include <QFileDialog>
#include <QFileInfo>
#include <QJsonArray>
#include <QJsonDocument>
#include <QJsonObject>
#include <QMessageBox>
#include <QMetaObject>
#include <QProcess>
#include <QProcessEnvironment>
#include <QStandardPaths>
#include <QStringList>
#include <QWidget>

namespace
{
    BeamData *beamDataFromGlobal()
    {
        if (FITKAPP == nullptr || FITKAPP->getGlobalData() == nullptr)
            return nullptr;
        return FITKAPP->getGlobalData()->getData<BeamData>(AppFrame::FITKGlobalDT::GDTOther + 1);
    }
}

void OperModel::OperBeamRun::appendLog(BeamData *beam, const QString &text)
{
    if (beam == nullptr)
        return;
    beam->logText += text;
    beam->logText += QLatin1Char('\n');
    emit beam->logAppended(text);
}

void OperModel::OperBeamRun::setStatus(BeamData *beam, const QString &text, bool error)
{
    if (beam == nullptr)
        return;
    beam->statusText = text;
    beam->statusError = error;
}

void OperModel::OperBeamRun::applyViewAdaptor(BeamData *beam)
{
    if (beam == nullptr)
        return;
    BeamViewAdaptor *va = FITKVIEWADAPTORFACTORY->createT<BeamViewAdaptor>(QStringLiteral("BeamModel"), QStringLiteral("BeamData"));
    if (va == nullptr)
        return;
    va->setDataObject(beam);
    va->adapt();
    delete va;
}

bool OperModel::OperBeamRun::execGUI()
{
    return true;
}

bool OperModel::OperBeamRun::execProfession()
{
    const QString action = (_emitter != nullptr) ? _emitter->objectName() : QString();
    BeamData *beam = beamDataFromGlobal();
    if (beam == nullptr)
        return false;

    if (action == QLatin1String("actionBeamPresetSimply"))
        return applyPreset(beam, 0);
    if (action == QLatin1String("actionBeamPresetCantilever"))
        return applyPreset(beam, 1);
    if (action == QLatin1String("actionBeamImportModel"))
        return importModel(beam);

    // Operator 可以直接访问 UI：让业务面板把当前表单与路径同步到数据对象 BeamData
    if (FITKAPP->getGlobalData() != nullptr)
    {
        QWidget *mw = FITKAPP->getGlobalData()->getMainWindow();
        QObject *panel = (mw != nullptr) ? mw->findChild<QObject *>(QStringLiteral("BeamBridgePanel")) : nullptr;
        if (panel != nullptr)
            QMetaObject::invokeMethod(panel, "syncFormToData", Qt::DirectConnection);
    }

    if (action == QLatin1String("actionBeamValidate"))
        return runFlow(beam, true);
    if (action == QLatin1String("actionBeamRun"))
        return runFlow(beam, false);
    return false;
}

bool OperModel::OperBeamRun::applyPreset(BeamData *beam, int index)
{
    if (beam == nullptr)
        return false;

    const QString key = (index == 1) ? QStringLiteral("cantilever_tip") : QStringLiteral("simple_uniform");
    QList<BeamPreset> presets;
    QString presetError;
    if (BeamReqBuilder::loadPresets(beam->workDir, &presets, &presetError))
    {
        for (const BeamPreset &p : presets)
        {
            if (p.key == key)
            {
                beam->form = p.form;
                emit beam->formUpdated();
                appendLog(beam, QStringLiteral("已载入预设（来源 ui_params/presets.py）：%1").arg(p.title));
                return true;
            }
        }
    }

    // 回退：--form-spec 读取失败时使用内置示例值（与 ui_params/presets.py 保持一致）
    BeamFormData data;
    if (index == 1)
    {
        data.bridgeType = QStringLiteral("cantilever");
        BeamCaseForm c;
        c.id = QStringLiteral("LC3");
        c.name = QStringLiteral("自由端集中力");
        c.kind = QStringLiteral("point");
        c.P = QStringLiteral("50000");
        c.x = QStringLiteral("20");
        data.cases.append(c);
        beam->form = data;
        emit beam->formUpdated();
        appendLog(beam, QStringLiteral("已载入示例：悬臂梁自由端集中力 P=50 kN @ x=20 m（V-003，x=0 固端、x=L 自由端）"));
    }
    else
    {
        data.bridgeType = QStringLiteral("simply_supported");
        BeamCaseForm c;
        c.id = QStringLiteral("LC1");
        c.name = QStringLiteral("全跨均布");
        c.kind = QStringLiteral("uniform");
        c.q = QStringLiteral("10000");
        data.cases.append(c);
        beam->form = data;
        emit beam->formUpdated();
        appendLog(beam, QStringLiteral("已载入示例：简支梁全跨均布 q=10 kN/m（V-001）"));
    }
    return true;
}

bool OperModel::OperBeamRun::importModel(BeamData *beam)
{
    if (beam == nullptr)
        return false;

    QWidget *mw = (FITKAPP != nullptr && FITKAPP->getGlobalData() != nullptr) ? FITKAPP->getGlobalData()->getMainWindow() : nullptr;
    QString filePath = beam->pendingImportPath.trimmed();
    beam->pendingImportPath.clear();

    if (filePath.isEmpty())
    {
        if (beam->silentMode || mw == nullptr)
        {
            appendLog(beam, QStringLiteral("导入模型失败：未指定模型文件路径"));
            beam->lastImportOk = false;
            setStatus(beam, QStringLiteral("导入模型失败：未指定模型文件"), true);
            emit beam->dataChanged();
            return false;
        }
        const QString modelDir = QDir(beam->workDir).absoluteFilePath(QStringLiteral("fixtures/models"));
        const QString startDir = QDir(modelDir).exists() ? modelDir : beam->workDir;
        filePath = QFileDialog::getOpenFileName(mw,
                                                QStringLiteral("导入梁桥模型文件（几何/材料参数或 req.json）"),
                                                startDir,
                                                QStringLiteral("梁桥模型文件 (*.json);;所有文件 (*)"));
        if (filePath.isEmpty())
        {
            appendLog(beam, QStringLiteral("已取消导入模型"));
            return false;
        }
    }

    const QString absPath = QDir::isAbsolutePath(filePath)
        ? QDir::cleanPath(filePath)
        : QDir(beam->workDir).absoluteFilePath(filePath);

    BeamFormData parsed;
    QString modelName;
    QString err;
    if (!BeamReqBuilder::loadModelFile(absPath, beam->form, &parsed, &modelName, &err))
    {
        beam->lastImportOk = false;
        appendLog(beam, QStringLiteral("导入模型失败：%1（%2）").arg(err, QDir::toNativeSeparators(absPath)));
        setStatus(beam, QStringLiteral("导入模型失败：%1").arg(err.left(120)), true);
        emit beam->dataChanged();
        if (!beam->silentMode && mw != nullptr)
            QMessageBox::warning(mw, QStringLiteral("导入模型失败"), err);
        return false;
    }

    beam->form = parsed;
    beam->modelFilePath = filePath;
    beam->modelName = modelName;
    beam->lastImportOk = true;
    // 模型变化后旧计算结果不再对应当前几何：清空结果，3D 视图只显示新模型梁体
    beam->res = QJsonObject();
    beam->lastResRelPath.clear();
    beam->lastRunOk = false;
    emit beam->formUpdated();

    const QString typeText = (parsed.bridgeType == QStringLiteral("cantilever"))
        ? QStringLiteral("悬臂梁") : QStringLiteral("简支梁");
    appendLog(beam, QStringLiteral("已导入模型：%1（%2，L=%3 m，b=%4 m，h=%5 m，E=%6 Pa，nu=%7），来源：%8")
                        .arg(modelName, typeText, parsed.L, parsed.b, parsed.h, parsed.E, parsed.nu,
                             QDir::toNativeSeparators(absPath)));

    // 可视化适配器：把导入的几何模型绘制到 FastCAE 原生 3D 视图（梁体）
    beam->lastViewOk = false;
    applyViewAdaptor(beam);
    if (beam->lastViewOk)
        appendLog(beam, QStringLiteral("模型已在 FastCAE 原生 3D 视图显示（梁体）"));
    else
        appendLog(beam, QStringLiteral("提示：当前无可用 3D 视图，模型仅回填参数"));

    setStatus(beam, QStringLiteral("已导入模型：%1（%2，L=%3 m），3D 梁体已显示").arg(modelName, typeText, parsed.L), false);
    emit beam->dataChanged();
    return true;
}

int OperModel::OperBeamRun::runPostExport(BeamData *beam, const QString &resPath, const QString &outDir,
                                          QString *stdoutText, QString *stderrText)
{
    if (stdoutText) stdoutText->clear();
    if (stderrText) stderrText->clear();

    const QString absRes = BeamFlow::absInWorkDir(beam->workDir, resPath);
    const QString absOut = BeamFlow::absInWorkDir(beam->workDir, outDir);
    QProcess proc;
    QProcessEnvironment env = QProcessEnvironment::systemEnvironment();
    env.remove(QStringLiteral("PYTHONHOME"));   // 内嵌 Python37 的 HOME，不能传给外部 Python 3.x
    env.remove(QStringLiteral("PYTHONPATH"));
    env.insert(QStringLiteral("PYTHONIOENCODING"), QStringLiteral("utf-8"));
    env.insert(QStringLiteral("PYTHONUTF8"), QStringLiteral("1"));
    proc.setProcessEnvironment(env);
    proc.setWorkingDirectory(beam->workDir);
    proc.setProcessChannelMode(QProcess::SeparateChannels);

    QStringList args;
    args << QStringLiteral("post_export/post_export.py")
         << QStringLiteral("--res") << absRes
         << QStringLiteral("--outdir") << absOut;

    proc.start(BeamSolverDriver::pythonExecutable(), args);
    if (!proc.waitForStarted(15000))
    {
        if (stderrText)
            *stderrText = QStringLiteral("无法启动后处理进程（python 不可用）：%1").arg(proc.errorString());
        return 3;
    }
    if (!proc.waitForFinished(120000))
    {
        proc.kill();
        proc.waitForFinished(3000);
        if (stderrText)
            *stderrText = QStringLiteral("后处理进程超时（120000 ms）");
        return 3;
    }
    if (stdoutText) *stdoutText = QString::fromUtf8(proc.readAllStandardOutput()).trimmed();
    if (stderrText) *stderrText = QString::fromUtf8(proc.readAllStandardError()).trimmed();
    if (proc.exitStatus() != QProcess::NormalExit)
        return 3;
    return proc.exitCode();
}

bool OperModel::OperBeamRun::runFlow(BeamData *beam, bool buildOnly)
{
    if (beam == nullptr)
        return false;

    QWidget *mw = (FITKAPP != nullptr && FITKAPP->getGlobalData() != nullptr) ? FITKAPP->getGlobalData()->getMainWindow() : nullptr;
    const QString workDir = QDir(beam->workDir).absolutePath();
    const QString reqCli = QDir(workDir).absoluteFilePath(QStringLiteral("ui_params/req_cli.py"));
    const QString solvePy = QDir(workDir).absoluteFilePath(QStringLiteral("model_solver/solve.py"));
    const QString postPy = QDir(workDir).absoluteFilePath(QStringLiteral("post_export/post_export.py"));
    if (!QFileInfo::exists(reqCli) || !QFileInfo::exists(solvePy) || !QFileInfo::exists(postPy))
    {
        const QString msg = QStringLiteral("工作目录缺少 ui_params/req_cli.py、model_solver/solve.py 或 post_export/post_export.py：%1（请用 -workdir 指定仓库根目录）").arg(QDir::toNativeSeparators(workDir));
        appendLog(beam, msg);
        setStatus(beam, msg.left(140), true);
        beam->lastRunOk = false;
        emit beam->dataChanged();
        if (!beam->silentMode && mw != nullptr)
            QMessageBox::warning(mw, QStringLiteral("工作目录无效"), msg);
        return false;
    }

    const QString reqRel = beam->reqPath.trimmed();
    const QString resRel = beam->resPath.trimmed();
    if (reqRel.isEmpty() || resRel.isEmpty())
    {
        const QString msg = QStringLiteral("请填写 req.json 与 res.json 输出路径。");
        appendLog(beam, msg);
        beam->lastRunOk = false;
        emit beam->dataChanged();
        if (!beam->silentMode && mw != nullptr)
            QMessageBox::warning(mw, QStringLiteral("路径不完整"), msg);
        return false;
    }

    // Python 环境预检——缺少解释器时给中文指引，不把 QProcess 英文错误直接抛给用户
    if (QStandardPaths::findExecutable(QStringLiteral("python")).isEmpty()
        && QStandardPaths::findExecutable(QStringLiteral("python3")).isEmpty())
    {
        const QString msg = QStringLiteral("未找到 Python 解释器：请安装 Python 3.9+ 并将 python 加入 PATH 后重试。");
        appendLog(beam, msg);
        setStatus(beam, QStringLiteral("未找到 Python 解释器，请检查 PATH"), true);
        beam->lastRunOk = false;
        emit beam->dataChanged();
        if (!beam->silentMode && mw != nullptr)
            QMessageBox::warning(mw, QStringLiteral("缺少 Python 环境"), msg);
        return false;
    }
    beam->lastPostRc = -1;

    const BeamFormData form = beam->form;
    QApplication::setOverrideCursor(Qt::WaitCursor);

    appendLog(beam, QString());
    appendLog(beam, QStringLiteral("== 1/3 校验输入并生成 req.json（python ui_params/req_cli.py --spec out/ui_form.json --out %1）==").arg(reqRel));

    // 原始表单 JSON 由 IO 适配器写出（文件 <-> 数据对象），校验进程仍由 ui_params/req_cli.py 执行
    const QString rawRel = QStringLiteral("out/ui_form.json");
    BeamReqBuildResult br;
    BeamJsonIOAdaptor *rawIo = FITKIOADAPTORFACTORY->createT<BeamJsonIOAdaptor>(QStringLiteral("BEAMJSON"), QStringLiteral("BeamData"));
    if (rawIo != nullptr)
    {
        rawIo->setDataObject(beam);
        rawIo->setTarget(BeamJsonIOAdaptor::TargetRaw);
        rawIo->setFilePath(BeamFlow::absInWorkDir(workDir, rawRel));
        rawIo->setPayload(BeamReqBuilder::toRawJson(form));
        const bool written = rawIo->adaptW();
        const QString ioErr = rawIo->lastError();
        delete rawIo;
        if (written)
            br = BeamReqBuilder::runCli(workDir, rawRel, reqRel);
        else
        {
            br.exitCode = 3;
            br.message = ioErr;
        }
    }
    else
    {
        br = BeamReqBuilder::build(form, workDir, rawRel, reqRel);
    }

    if (!br.ok)
    {
        const QString detail = br.stderrText.isEmpty() ? br.message : br.stderrText;
        appendLog(beam, detail);
        // 按问题清单中的契约错误码追加中文处理建议（E_UNSUPPORTED_TYPE / E_INVALID_VALUE 等）
        const QString hint = BeamFlow::formatErrorHints(BeamFlow::errorCodesInText(detail));
        if (!hint.isEmpty())
            appendLog(beam, hint);
        beam->lastRunOk = false;
        beam->lastSummary = br.message;
        QApplication::restoreOverrideCursor();
        setStatus(beam, QStringLiteral("输入校验失败（退出码 %1），未生成 req.json").arg(br.exitCode), true);
        emit beam->dataChanged();
        if (!beam->silentMode && mw != nullptr)
        {
            QMessageBox::warning(mw, QStringLiteral("输入校验失败"),
                                 QStringLiteral("输入未通过 ui_params 校验，未生成 req.json（请修正后重试）：\n\n%1").arg(detail));
        }
        return false;
    }
    appendLog(beam, br.stdoutText.isEmpty() ? br.message : br.stdoutText);

    // req.json 读回数据对象（IO 适配器）
    if (BeamJsonIOAdaptor *reqIo = FITKIOADAPTORFACTORY->createT<BeamJsonIOAdaptor>(QStringLiteral("BEAMJSON"), QStringLiteral("BeamData")))
    {
        reqIo->setDataObject(beam);
        reqIo->setTarget(BeamJsonIOAdaptor::TargetReq);
        reqIo->setFilePath(BeamFlow::absInWorkDir(workDir, reqRel));
        reqIo->adaptR();
        delete reqIo;
    }

    if (buildOnly)
    {
        beam->lastRunOk = true;
        beam->lastSummary = br.stdoutText.isEmpty() ? br.message : br.stdoutText;
        QApplication::restoreOverrideCursor();
        setStatus(beam, QStringLiteral("校验通过，已生成 %1（退出码 0）").arg(reqRel), false);
        emit beam->dataChanged();
        return true;
    }

    appendLog(beam, QString());
    appendLog(beam, QStringLiteral("== 2/3 运行求解（python model_solver/solve.py --in %1 --out %2）==").arg(reqRel, resRel));
    BeamRunController controller;
    const BeamRunResult rr = controller.run(reqRel, resRel, workDir);
    beam->req = rr.req;
    beam->res = rr.res;
    beam->lastResRelPath = resRel;
    beam->lastRunOk = rr.ok;
    beam->lastSummary = rr.summary;
    appendLog(beam, rr.summary);
    // 求解失败时按 res.json 中的契约错误码追加中文处理建议（含失败工况）
    if (!rr.ok)
    {
        const QString solveHint = BeamFlow::formatErrorHints(BeamFlow::errorCodesInRes(rr.res));
        if (!solveHint.isEmpty())
            appendLog(beam, solveHint);
    }

    QString outDirRel = beam->outDir.trimmed();
    if (outDirRel.isEmpty())
        outDirRel = QStringLiteral("out/post_export");
    beam->outDir = outDirRel;

    if (!rr.res.isEmpty())
    {
        if (!rr.ok)
            appendLog(beam, QStringLiteral("求解未完全成功（退出码 %1）：%2；仍尝试展示成功工况").arg(rr.exitCode).arg(rr.message));
        appendLog(beam, QString());
        appendLog(beam, QStringLiteral("== 3/3 后处理导出（python post_export/post_export.py --res %1 --outdir %2）==").arg(resRel, outDirRel));
        QString poOut, poErr;
        const int poRc = runPostExport(beam, resRel, outDirRel, &poOut, &poErr);
        beam->lastPostRc = poRc;
        if (!poOut.isEmpty())
            appendLog(beam, poOut);
        if (!poErr.isEmpty())
            appendLog(beam, poErr);
        appendLog(beam, QStringLiteral("后处理退出码: %1").arg(poRc));
        if (poRc != 0)
            appendLog(beam, BeamFlow::postExportFailureHint(BeamFlow::absInWorkDir(workDir, outDirRel)));

        // 可视化适配器：把 BeamData 的梁几何 + 各成功工况挠曲线渲染到原生 3D 视图
        applyViewAdaptor(beam);
        if (beam->lastViewOk && beam->lastViewCurveCount > 0)
        {
            QStringList curveIds;
            const QJsonArray resArr = rr.res.value(QStringLiteral("results")).toArray();
            for (const QJsonValue &v : resArr)
            {
                const QJsonObject r = v.toObject();
                if (r.value(QStringLiteral("ok")).toBool(false) && r.value(QStringLiteral("x")).toArray().size() >= 2)
                    curveIds.append(r.value(QStringLiteral("case_id")).toString());
            }
            appendLog(beam, QStringLiteral("3D 视图已更新：梁体 + %1 条挠曲线（%2；各工况统一缩放、颜色区分）")
                                .arg(beam->lastViewCurveCount)
                                .arg(curveIds.join(QStringLiteral(" / "))));
        }
        beam->switchToResultTab = (rr.ok && poRc == 0);
    }
    else
    {
        beam->switchToResultTab = false;
    }

    QApplication::restoreOverrideCursor();
    // 完整流程成功 = 求解成功 且 后处理退出码为 0（R-010 / BUG-009）
    const bool postOk = rr.res.isEmpty() || (beam->lastPostRc == 0);
    const bool flowOk = rr.ok && postOk;
    beam->lastRunOk = flowOk;
    if (flowOk)
        setStatus(beam, QStringLiteral("运行成功（退出码 0，耗时 %1 ms）").arg(rr.elapsedMs), false);
    else if (rr.ok)
        setStatus(beam, QStringLiteral("求解成功但后处理失败（退出码 %1），详见日志").arg(beam->lastPostRc), true);
    else
        setStatus(beam, QStringLiteral("运行失败（退出码 %1）：%2").arg(rr.exitCode).arg(rr.message.left(120)), true);

    emit beam->dataChanged();
    return flowOk;
}
