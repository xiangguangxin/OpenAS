简体中文 | [English](README.en.md)

# OpenAS 插件资源

入口清单位于 [.claude-plugin/plugin.json](.claude-plugin/plugin.json)。从任意项目用 `claude --plugin-dir /absolute/path/to/this-directory` 加载本目录；开发时保存后在会话内 `/reload-plugins`。安装、卸载和验证命令见仓库 README。

资源以本目录为根，与使用项目的 `.claude` 无关：

- [agents](agents)：cto、product-manager、researcher、ux-designer、red-team、security-reviewer、tech-writer、developer、test-engineer、performance-engineer、it、verifier；Claude 原生角色使用 `openas:` 命名空间。
  新增角色可由 Claude Code 按需调用；现有 Codex CLI 工作流仍按各自既定路线执行，不会自动加入这些角色。
- [skills](skills)：80 个可按需使用的技能，含 Agent 接口与上下文设计、证据驱动的代码简化、可编辑 PPT 制作、GitHub 外部技能发现、引入与融合生成、技术调研、方案选型、代码库分析与变更影响、架构符合性检查与演进、文档编写与独立评审、PR 评审跟进、CI/CD 与依赖升级、版本发布、竞品、路线图、测试策略、集成测试与覆盖率分析、交互与可访问性、性能分析、安全评审、事故响应、四象限 Debug、绘图和项目记忆。
- [团队契约](references/team-contract.md)：需求、范围、角色交接、证据和失败回环。
- [项目适配](references/project-context.md)：按目标仓库选择技术栈、运行命令、领域约束和验收。
- [工作流](workflows/README.md)：可选 Codex 执行入口；JS 模板需要宿主。
- [记忆](memory/README.md)：运行数据位于使用项目的 `.openas/memory/`。

可选 [MCP 集成](integrations/README.md) 提供 Playwright、GitHub 与 Context7 的配置示例和使用指引。

不附带自动执行的 hooks、MCP 服务或后台监听进程。读取技能不等于安装工具或授予执行目标的权限。不预设项目语言、框架、业务或目录；新项目沿用自己的构建、复现与验收命令。默认工作流示例为独立分页工具，历史报告不作为新项目知识。

- 润色已有正文时用 [humanizer](skills/writing/humanizer/SKILL.md) 编辑英文，用 [humanizer-zh](skills/writing/humanizer-zh/SKILL.md) 编辑中文。

- Office 内容与操作分开：[office](skills/office/SKILL.md) 路由 DOCX、XLSX、现有 PPTX、渲染、PDF 导出与公式重算；系统工具为可选环境依赖。

- [PDF 文字提取](skills/pdf-extraction/SKILL.md)：指定页或全文输出 TXT/JSON，保留实际页码及指纹，分别记录空文本和失败页；不自动 OCR。

- [结论与证据共享规则](references/evidence-policy.md)：结论绑定证据、证据绑定对象版本、未验证明确标注、失效证据不得复用。全部自有角色/技能统一引用，上游 REA 保持原样。

## 软件重建

使用 [software-reconstruction](skills/software-reconstruction/SKILL.md) 将授权观测转成独立规格、自己的实现与可信比较。原生入口为 `python workflows/reconstruct.py --help`。该流程吸收 Craft Anything 的方法，不依赖其运行器或子模块；未知项、参考指纹和停滞预算沿用证据优先原则。

## 决策、规格与专项能力

- [decision-mapping](skills/decision-mapping/SKILL.md) → [spec-driven-development](skills/spec-driven-development/SKILL.md) → [writing-plans](skills/writing-plans/SKILL.md)：按任务需要消除未知、约定行为与拆分可验收任务。
- [security-review](skills/security-review/SKILL.md) 增加按需深度审计记录；研究和动效方法分别融入 technical-research 与 interaction-design。
- React 组件、Remotion 媒体、Neon 和 Azure 消息能力按 `capabilities` 显式选择，详见 [workflow-routing](skills/workflow-routing/SKILL.md)。
- 固定提交、许可和方法映射见[来源清单](references/skill-methods/NOTICE.md)。技能接入不代表这些外部服务或原生客户端已经完成验收。
