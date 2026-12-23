#ifndef __BEAM_BRIDGE_REQBUILDER__
#define __BEAM_BRIDGE_REQBUILDER__

#include "OperatorsModelAPI.h"

#include <QJsonObject>
#include <QList>
#include <QString>

/**
 * @brief 单个工况的表单输入（全部保存为字符串，规则只在 ui_params/validator.py 维护）
 */
struct BeamCaseForm
{
    QString id;
    QString name;
    QString kind;   ///< uniform / point
    QString q;      ///< N/m（kind=uniform）
    QString P;      ///< N（kind=point）
    QString x;      ///< m（kind=point）
};

/**
 * @brief 单个荷载组合（线性叠加）的表单输入：表达式如 LC1*1.0 + LC2*1.0
 */
struct BeamCombinationForm
{
    QString id;     ///< 组合编号（1~16 位字母/数字/下划线/短横线，不可与工况 id 重复）
    QString name;   ///< 组合名称（可选）
    QString expr;   ///< 叠加表达式：工况编号[ * 系数]，多项用 + 连接；系数缺省 1.0
};

/**
 * @brief 参数/工况表单数据：字段与 ui_params/form_spec.py 一一对应
 */
struct BeamFormData
{
    QString bridgeType = QStringLiteral("simply_supported");
    QString L = QStringLiteral("20");
    QString b = QStringLiteral("0.3");
    QString h = QStringLiteral("0.8");
    QString E = QStringLiteral("30000000000");
    QString nu = QStringLiteral("0.2");
    QList<BeamCaseForm> cases;
    QList<BeamCombinationForm> combinations;   ///< 可选：多工况线性叠加组合
    QString method = QStringLiteral("analytic");
    QString nPoints = QStringLiteral("101");
};

/**
 * @brief ui_params 预设（唯一来源 ui_params/presets.py，经 req_cli.py --form-spec 读取）
 */
struct BeamPreset
{
    QString key;         ///< presets 键：simple_uniform / cantilever_tip / ...
    QString title;       ///< 界面/日志用标题
    BeamFormData form;   ///< 已转换为表单字符串的预设值
    QJsonObject raw;     ///< --form-spec 输出的 presets[key].raw（用于一致性核对）
};

/**
 * @brief 校验并生成 req.json 的结果
 */
struct BeamReqBuildResult
{
    bool ok = false;
    int exitCode = 3;        ///< 0 成功；2 校验失败 / JSON 无法解析；3 写出失败或进程异常
    QString message;         ///< 一句话结论或错误说明
    QString stdoutText;      ///< req_cli.py 标准输出（成功摘要）
    QString stderrText;      ///< req_cli.py 标准错误（中文问题清单）
    QString rawPath;         ///< 写入的原始表单 JSON 路径
    QString reqPath;         ///< 生成的 req.json 路径
};

/**
 * @brief 表单 -> raw form JSON -> 外部进程调用 ui_params/req_cli.py --spec ... --out ...
 *
 * 设计要点：C++ 侧不重写校验规则，所有字段约束、错误码与中文提示由 ui_params 统一维护，
 * 与 solve.py 的外部进程驱动方式一致（见 Issue #6 路线 A / R-002）。
 */
class OperatorsModelAPI BeamReqBuilder
{
public:
    static QJsonObject toRawJson(const BeamFormData &data);

    /**
     * @brief 从梁桥几何模型文件内容解析表单（模型管理：几何模型文件导入）
     *
     * 支持两种 JSON：
     *  1) 梁桥几何模型文件：{ "model": { "name"?, "type", "L", "b", "h", "E", "nu"? } }（或 "bridge" / "geometry" 对象）
     *  2) req.json（含 bridge + cases + solver）：同时回填工况与求解选项
     * 文件未包含 cases/solver 时保留 fallback 中的对应内容（仅替换几何/材料参数）。
     * @param modelName 可选输出：模型名称（model.name / name / 文件名）
     */
    static bool fromModelJson(const QJsonObject &obj, const BeamFormData &fallback, BeamFormData *out,
                              QString *modelName = nullptr, QString *error = nullptr);

    /**
     * @brief 读取并解析模型文件（*.model.json 或 req.json）
     */
    static bool loadModelFile(const QString &filePath, const BeamFormData &fallback, BeamFormData *out,
                              QString *modelName = nullptr, QString *error = nullptr);

    /**
     * @brief 写出原始表单 JSON 并调用 req_cli.py 校验生成 req.json
     * @param rawPath 原始表单 JSON（相对路径按 workDir 解析）
     * @param reqPath 输出 req.json（相对路径按 workDir 解析；校验失败时不覆盖旧文件）
     */
    static BeamReqBuildResult build(const BeamFormData &data, const QString &workDir,
                                    const QString &rawPath, const QString &reqPath, int timeoutMs = 60000);

    /**
     * @brief 仅写出原始表单 JSON（可改由 BeamJsonIOAdaptor::adaptW 完成写出，再由 runCli 校验）
     */
    static bool writeRawForm(const BeamFormData &data, const QString &workDir, const QString &rawPath, QString *error = nullptr);

    /**
     * @brief 仅执行外部进程校验：python ui_params/req_cli.py --spec <raw> --out <req>
     */
    static BeamReqBuildResult runCli(const QString &workDir, const QString &rawPath, const QString &reqPath, int timeoutMs = 60000);

    /**
     * @brief 调用 `python ui_params/req_cli.py --form-spec` 读取 presets[*].raw
     *
     * 主窗口预设按钮的数据由此加载，C++ 侧不再硬编码一份预设（R-011 / BUG-010）。
     * 失败时返回 false，调用方回退内置预设并在日志提示。
     */
    static bool loadPresets(const QString &workDir, QList<BeamPreset> *presets, QString *error = nullptr,
                            int timeoutMs = 30000);
};

#endif // !__BEAM_BRIDGE_REQBUILDER__
