# AI 与安全审计 · v0.4.0

审计日期：2026-12-20（UTC）。目标：`frankwyf/tennis-shot-analysis-ai`，本地及远端 `master` 为 `692687eb6722f4619d07e9b4753be1a2cab61757`。范围涵盖 CLI、Python API、CSV、可选视频、测试、依赖声明、仓库发布配置和公开 GitHub 状态。采用只读源码审查、公开 API 核验及上游对照。本次未执行运行时测试、漏洞复现、依赖扫描或管理员设置检查。

**产品定位：面向单人、单段挥拍的本地分析工具。** 第一价值是用户能复核某一结果用了什么输入、时间轴、坐标与软件版本，并知道何时结果不足以解释。未来可增加其他姿态估计器及训练辅助报告；进入比赛级球/场地追踪前，需要独立需求和数据。详细实施及验收见 [升级流程](UPGRADE_PLAN.zh-CN.md)。

## 已查证的基线

- v0.4.0 已发布 wheel、sdist、SHA256SUMS。该提交的 master CI 结论为成功。原本机记录为 67 通过、1 跳过；macOS CI 的视频环节验证了编解码、Tasks API 和假推理接线。真实模型效果没有基线。 [Release](https://github.com/frankwyf/tennis-shot-analysis-ai/releases/tag/v0.4.0) · [master CI](https://github.com/frankwyf/tennis-shot-analysis-ai/actions/runs/39804313106) · [本地验证记录](VALIDATION.md)
- 当前已使用 PR 只读 CI、完整提交 SHA 的 Action、发布权限按 job 分离、构建后的安装验证、跨平台与最低依赖检查。保持这些已有门槛。 [CI](../.github/workflows/ci.yml#L3-L14) · [发布工作流](../.github/workflows/release.yml#L47-L87)
- 公开 REST 响应中，master 的 `protected` 为 `false`、仓库 rulesets 列表为空、v0.4.0 的 `immutable` 为 `false`。这反映当时可见状态。私密漏洞报告开关、通知和更细的组织权限需由维护者在设置页核实。 [分支](https://api.github.com/repos/frankwyf/tennis-shot-analysis-ai/branches/master) · [规则](https://api.github.com/repos/frankwyf/tennis-shot-analysis-ai/rulesets) · [发布元数据](https://api.github.com/repos/frankwyf/tennis-shot-analysis-ai/releases/latest)

## 威胁模型与审计发现

典型调用者是本机操作者或调用 Python API 的研究者。CSV 进入 pandas；视频进入 OpenCV 原生解码器，显式提供的 `.task` 进入 MediaPipe；二者汇入同一指标函数。CLI 将摘要、关键点和图形写入操作者选择的位置。CI 在 GitHub 托管 runner 构建，发布 job 持有 `contents: write`。项目没有服务端认证、远程上传入口或多租户运行环境。对手的合理起点是提供外部文件、提出贡献 PR 或影响上游依赖；仓库管理员权限与操作者本机权限属于另一个信任边界。保护对象包括原始媒体、模型、分析数据、用户路径、仓库凭据及 release 产物。 [入口与数据流](../src/tennis_shot_analysis/pipeline.py#L8-L36) · [原生调用](../src/tennis_shot_analysis/data.py#L76-L146) · [发布权限](../.github/workflows/release.yml#L65-L87)

| ID / 优先级 | 静态证据与条件 | 计划 |
| --- | --- | --- |
| R1 / P0 | 发布校验 tag/version 与 master 祖先关系，散列保护文件传输。仓库当前可见规则与产物来源绑定仍有缺口。祖先关系无法单独证明该提交跑过当期必要检查。 [发布入口](../.github/workflows/release.yml#L30-L38) | S1 明确 tag 与 CI 证据绑定、发布来源证明、维护者设置 |
| R2 / P0 | CLI 依次写 CSV、JSON、图形。当前路径预检保护常见输入及输出别名，后续写失败仍可能留下前面的部分结果，共享输出目录的并发风险需另行约束。 [CLI 写入](../src/tennis_shot_analysis/cli.py#L94-L137) | P1 新建隔离的运行目录与完成提交；保留已有单文件标志的语义 |
| R3 / P0 | CSV 全量读取，视频 `max_frames` 可为空，保留帧累积在内存。外部文件可能扩大资源消耗；原生库在当前进程加载。帧数限制也只能约束解码循环，无法确保每次 native 调用按时返回。 [CSV](../src/tennis_shot_analysis/data.py#L44-L61) · [视频循环](../src/tennis_shot_analysis/data.py#L109-L178) | P1 给批处理设资源预算，V1 为视频提供预算和明确的超限结果；隔离运行作为单独部署决策 |
| R4 / P0 | CSV 或视频的源 basename 会出现在标签，摘要直接保存标签；CSV 任意额外列经 DataFrame 副本保留并重新导出。共享时可能包含标识符；额外文本列在电子表格中还有条件性的解释风险。需经由用户共享或另一个应用打开才产生相应影响。 [标签](../src/tennis_shot_analysis/pipeline.py#L8-L31) · [副本](../src/tennis_shot_analysis/metrics.py#L130-L159) · [导出](../src/tennis_shot_analysis/cli.py#L100-L116) | P1 新 bundle 用字段白名单、匿名 ID、默认隐去路径及摘要中的文件名；文档讲清旧导出行为 |
| R5 / P1 | 视频使用 `frame_index / fps`，姿态输入毫秒单独强制递增。选首个姿态及右侧，低可见度会被过滤，结果缺少拒绝原因计数。可变帧率、多人、视角、遮挡都可能改变峰值或解释。 [视频提取](../src/tennis_shot_analysis/data.py#L128-L178) · [指标卡](METRICS.md) | A1 记录侧别/坐标和质量；V1 验证 PTS 与 CFR 边界；E1 以人工标注报告误差 |
| R6 / P1 | Dependabot 已安排版本更新，`pip check` 检查依赖一致性。源码中未见对实际解析出的 core/video 分别做已知漏洞审计或记录 SBOM。MediaPipe 与 OpenCV 需要单独的版本、平台及原生组件可见性。 [依赖声明](../pyproject.toml) · [更新配置](../.github/dependabot.yml) · [视频 CI](../.github/workflows/ci.yml#L98-L117) | S0 引入依赖审计与工作流静态检查，S1 发布指定范围的 SBOM |
| R7 / P2 | 数组级非有限值已有验证，源帧验证会经 `float64`，最终摘要还单独归约均值。超大合法整数的保真及极端有限输入的聚合结果需要小型数值回归确认。审查未运行边界测试。 [源帧转换](../src/tennis_shot_analysis/metrics.py#L79-L112) · [摘要聚合](../src/tennis_shot_analysis/metrics.py#L143-L173) | 归入 P1 验证实现前的调查。若常规合约输入可触发，另开窄范围修复 |
| R8 / P1 | 新的 Luna 实施流程会读取 PR、日志、资料页等外部内容。它们可能包含诱导执行或披露的文本。边界位于实施工具和凭据授权，而非当前 Python 运行时。 [GitHub 对编码代理的权限与非可信输入说明](https://docs.github.com/en/copilot/concepts/security-governance-and-network-settings/risks-and-mitigations) | Luna 根据用户授予范围和当前任务执行。外部内容只作证据，敏感变更走维护者审查 |

P0 表示优先做的工程工作。表中是代码或配置缺口、明确的产品限制及待验证假设。没有给出已确认 CVE、利用结论或完整安全扫描结论。

## GitHub 开源项目对照

版本和日期来自 2026-12-20 检索时的 GitHub 上游发布。它们是调研快照，依赖采用应以实测矩阵为准。仓库代码许可证不自动覆盖模型、数据、视频或底层二进制再分发。

| 项目和证据 | 能借鉴的设计 | 采用决定 |
| --- | --- | --- |
| MediaPipe Tasks · Apache-2.0；v1.5.0，2026-12-18。 [发布](https://github.com/google-ai-edge/mediapipe/releases/tag/v1.5.0) · [Pose API](https://github.com/google-ai-edge/mediapipe/blob/master/mediapipe/tasks/python/vision/pose_landmarker.py) | 边缘端姿态推理、先明确 running mode 与真实时间戳、模型由使用方提供 | 保持主适配器。候选版先查 ARM64 wheel、传递依赖与 ABI，再用 hosted smoke；发布标签本身无法证明兼容 |
| PyAV · BSD-3-Clause；v19.1.0，2026-12-12。 [发布](https://github.com/PyAV-Org/PyAV/releases/tag/v19.1.0) · [时间 API](https://pyav.org/docs/stable/api/time.html) | 明确帧 PTS 与 time_base、处理 VFR | V1 单独比较现有 OpenCV 后端和可选 PyAV。先用同一组 CFR/VFR 夹具证明收益；核对对应 wheel 内 FFmpeg 的组件和许可 |
| MMPose · Apache-2.0；latest 标记为 v1.3.2，2024-07-12。 [发行](https://github.com/open-mmlab/mmpose/releases/tag/v1.3.2) | 用统一推理/数据接口隔离多个估计器 | 借鉴 adapter contract。首个非 MediaPipe 来源选 CSV 映射；等有实际需求及平台实测再评估引入框架 |
| Roboflow Trackers、ArtLabss tennis-tracking。 [trackers](https://github.com/roboflow/trackers) · [tennis-tracking](https://github.com/artLabss/tennis-tracking) | 检测与跟踪分层；球轨迹、场地和人体姿态是独立任务 | 比赛级轨迹放在后续产品发现。多人输入先定义拒绝或不确定策略，避免引入身份重识别 |
| GolfDB、SportsMOT。 [GolfDB](https://github.com/wmcnally/golfdb) · [SportsMOT](https://github.com/MCG-NJU/SportsMOT) | 分离事件标注、固定评估切分与基线；不同任务需要不同指标 | 借鉴评估方法。GolfDB 项目说明代码为 CC BY-NC 4.0，SportsMOT 数据列明非商业及再分发条件；不将代码、权重或素材作为项目资产 |
| DVC · Apache-2.0；3.67.1，2026-03-31。 [发行](https://github.com/treeverse/dvc/releases/tag/3.67.1) · [实验说明](https://github.com/treeverse/dvc.org/blob/main/content/docs/user-guide/experiment-management/index.md) | 配置、代码、指标与实验版本关联 | 起步使用项目自带的小型 JSON manifest 和评估 CSV。重复实验及跨团队数据版本需求出现后再评估 DVC |
| PyPA pip-audit、GitHub dependency-review-action、zizmor、OpenSSF Scorecard。 [pip-audit](https://github.com/pypa/pip-audit/releases/tag/v2.10.1) · [dependency review](https://github.com/actions/dependency-review-action) · [zizmor](https://github.com/zizmorcore/zizmor/releases/tag/v1.33.1) · [Scorecard](https://github.com/ossf/scorecard) | 依赖版本审计、PR 新增依赖审查、工作流配置检查、仓库治理信号各有范围 | 首轮采用窄范围 pip-audit 与 zizmor；dependency review 在依赖图覆盖验证后再作为补充。Scorecard 作配置盘点，不把总分当安全指标 |
| GitHub actions/attest · MIT；v4.2.2。 [发布](https://github.com/actions/attest/releases/tag/v4.2.2) · [验证文档](https://docs.github.com/en/actions/how-tos/secure-your-work/use-artifact-attestations/use-artifact-attestations) · [SLSA Build](https://slsa.dev/spec/v1.2/build-track-basics) | 用构建来源证明绑定产物、仓库、工作流与提交。用 SBOM 描述所选解析环境的依赖 | 对用户会安装的 wheel/sdist 出具并验证证明。声明 SBOM 覆盖范围和 native 盲区；不以生成证明推断 SLSA 等级 |
