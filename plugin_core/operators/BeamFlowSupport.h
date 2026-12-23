#ifndef __BEAM_FLOW_SUPPORT_H__
#define __BEAM_FLOW_SUPPORT_H__

#include "OperatorsModelAPI.h"

#include <QJsonObject>
#include <QString>
#include <QStringList>

/**
 * @brief 主流程通用辅助：路径解析、契约错误码 -> 中文处理建议、后处理失败定位建议
 *
 * 由操作器（OperBeamRun）与界面（BeamBridgeMainWindow）共用，集中维护避免提示文案散落。
 */
namespace BeamFlow
{
    /** 相对路径按 workDir 解析为绝对路径（已是绝对路径则仅 cleanPath） */
    OperatorsModelAPI QString absInWorkDir(const QString &workDir, const QString &path);

    /** 契约错误码 -> 中文处理建议（无映射返回空串） */
    OperatorsModelAPI QString errorCodeHint(const QString &code);

    /** 从文本（req_cli.py 问题清单 / solve.py 摘要）提取去重后的契约错误码 */
    OperatorsModelAPI QStringList errorCodesInText(const QString &text);

    /** 从 res.json 的顶层 error 与失败工况 error 提取去重后的错误码 */
    OperatorsModelAPI QStringList errorCodesInRes(const QJsonObject &res);

    /** 组装“处理建议：...”行；无可用映射时返回空串 */
    OperatorsModelAPI QString formatErrorHints(const QStringList &codes);

    /** 后处理 / 导出失败时的定位建议 */
    OperatorsModelAPI QString postExportFailureHint(const QString &absOutDir);
}

#endif // !__BEAM_FLOW_SUPPORT_H__
