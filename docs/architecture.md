# 插件架构与加载边界

中文 | [English](architecture.en.md)

OpenAS 仓库目前只分发一个原生插件 `openas`。顶层 marketplace 描述去哪找它，插件目录中的 manifest 描述它的身份；宿主负责发现 Skills、注册 Agents、启停及热加载。没有另造一个与客户端竞争的插件注册中心或常驻进程。

```text
OpenAS/.claude-plugin/marketplace.json
                 │ source: ./plugins/openas
                 ▼
     plugins/openas/.claude-plugin/plugin.json
                 │
        ┌────────┼───────────┐
        ▼        ▼           ▼
      skills/  agents/    workflows/（可选 Codex 适配器）
        │        │           │
        └─── references/ ────┘
                 │ 明确指定 consumer project
                 ▼
       使用项目/.openas/memory/
```

## 资源与状态

插件包含可版本化的提示、技能、参考资料、资源模板和可选脚本。资源间引用用插件内相对路径；Python 适配器从自身文件位置寻找角色、项目适配约定及记忆模块，不依赖使用项目的目录布局。

项目状态只属于使用项目。记忆 CLI 要求 `--root`，Codex 适配器提供 `--project-root`；插件目录以及其中的子目录不能成为记忆目标。插件删除后用户知识仍保留；不会把其他项目的 records.json 注入新项目。跨项目共享知识需明确审查和迁移，不通过全局单例隐式实现。

角色共用 [项目适配约定](../plugins/openas/references/project-context.md)，从目标仓库发现技术栈与验收，不增加固定项目配置格式。Codex 适配器将约定全文和完整任务传给每个角色；Claude 角色通过团队契约读取它，JS 宿主模板同时携带适配指引。Python、Node 是 OpenAS 脚本各自的运行依赖，不是使用项目必须采用的开发语言。

技能可放在 `skills/<技能ID>/` 或 `skills/<分组>/<技能ID>/`。在插件 manifest 的 `skills` 中声明分组路径，例如 `./skills/esl`。所有技能 ID 全局唯一，并与各自的目录名一致。Codex 安装器和工作流也按同一份清单解析技能，分组名不会出现在调用命令中。

## 生命周期

- 本地开发：`--plugin-dir` 加载指定插件目录，修改后会话内 `/reload-plugins` 应用。是否自动发现保存变化、缓存提示及可热加载的组件，以实际客户端为准。
- 持久使用：marketplace → install → enable/disable/uninstall → reload。客户端缓存的插件应走版本更新流程，不能假设改了仓库就已替换缓存。
- 正在执行的调用不保证切换到新代码；热加载适用于后续调用。没有后台服务，因此没有自建进程需要在卸载时终止。
- 本地快照应先运行结构/链接检查再 reload。失败时检查客户端插件错误面板，修复磁盘版本后重新 reload，或通过 Git 恢复已知版本；没有实现客户端版本回滚控制器。

## 客户端差异

Claude Code 原生消费 plugin.json 和 `openas:` 名称。OpenAS 的 Python 工具读取 manifest，为 Codex 解析技能分组并调用已安装的 Codex CLI。JS 编排脚本仍需要能注入 agent/args/log 的宿主。

同一团队原则不等于相同执行器：结构测试、模拟宿主测试、真实模型调用及原生 Claude 加载结果分开报告。REA 所需 MCP/分析工具为可选接入，不作为本插件的自动安装步骤。

## 编排与持久状态

Python 单任务执行器根据任务的 workflow 字段选择路线，并将成功阶段写入版本化步骤记录。恢复同时核对任务、执行选项、源码快照、规则指纹和阶段结果文件；源码或规则变化不能静默沿用旧评审。宿主检查与 verifier 会重新运行，修订预算保留。

handoff.json 用于当前任务交接，acceptance.json 区分机器检查与模型评审；它们与长期项目记忆分开。reviewed 表示只读评审已交付，不能自动作为实现 verified 的事实采集。

graph-runner.py 在启动客户端前校验依赖图，顺序执行节点并交接实际上游结果。失败阻断依赖节点，独立节点可继续；人工中断停止后续启动。当前不提供并发调度；显式图级 --resume 核对计划、工作区与已完成节点证据后恢复中断节点并推进下游，七个编排技能的入口见 [技能目录](../plugins/openas/skills)，操作示例见 [运行指南](../plugins/openas/workflows/README.md)。

## 实时活动与审计

Python 工作流将宿主阶段/检查和内置 Codex JSON 执行事件投影到 `activity-events.jsonl`，生成 `activity.html` 与 `audit.json`。相同记录服务于运行时观察和事后回溯；原有交付报告增加入口。模型计划、客户端事件和宿主观测标注不同来源，不采集模型内部推理。该层不替代检查点、验收或客户端访问控制。

当前覆盖 MCP 工具元数据、补丁路径、宿主注入的技能和已报告用量；读取审计、敏感访问判定、费用和策略拦截尚未实现。完整数据范围、未知状态和后续扩展见[实时活动与运行审计](agent-observability.md)。

## 结论与证据的共享约束

[共享规则](../plugins/openas/references/evidence-policy.md) 是自有角色和技能的统一依据。Python 角色请求显式包含规则正文，JS 模板要求宿主读取该资源；角色/技能引用不等于任意宿主自动载入。规则在资源指纹中，旧检查点仍需核对当前对象和规则。此层是行为约束，既有执行器检查不认证任意引用的语义真实性。
