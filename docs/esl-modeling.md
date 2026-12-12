# ESL 建模与性能分析

[English](#english) · [接入 OpenAS](../README.md#快速开始)

6 个技能和随附示例集中在 [ESL 目录](../plugins/openas/skills/esl)。技能 ID 与客户端调用命令保持一致。

从一个硬件问题开始选择技能。比如两路 DMA 共享出口，第二路响应比 RTL 晚一拍。先用 `esl-rtl-correlation` 确认延迟从哪个事件开始，再用 `esl-interconnect` 分析当拍的队列和仲裁条件。只有涉及 gem5 实现时才需要 `esl-gem5`。

| 任务 | 技能 | 应得到的结果 |
| --- | --- | --- |
| 拿到规格或 RTL，决定建模粒度 | [esl-modeling](../plugins/openas/skills/esl/esl-modeling/SKILL.md) | 模块边界、精度、观测点、验收用例 |
| 开发 SystemC/TLM-2.0 模型 | [esl-systemc-tlm](../plugins/openas/skills/esl/esl-systemc-tlm/SKILL.md) | 端口绑定、LT/AT 事务时序、时间同步检查 |
| 在 gem5 实现或定位模型 | [esl-gem5](../plugins/openas/skills/esl/esl-gem5/SKILL.md) | SimObject 参数、事件链、重试和统计窗口 |
| 研究 AXI、DMA、NoC 竞争 | [esl-interconnect](../plugins/openas/skills/esl/esl-interconnect/SKILL.md) | 逐拍仲裁表、背压、credit 与公平性检查 |
| 模型和 RTL 对不上 | [esl-rtl-correlation](../plugins/openas/skills/esl/esl-rtl-correlation/SKILL.md) | 首个事件差异、偏移量、回查信号 |
| 比较 CPU 或 NPU 方案 | [esl-performance](../plugins/openas/skills/esl/esl-performance/SKILL.md) | 指标口径、理论上限、参数对照和瓶颈证据 |

## 直接调用

这些技能随 OpenAS 插件一起安装。已有 Codex 项目可按[接入指南](../README.md#快速开始)更新。将下面任意一条发给对应客户端，按项目实际路径替换输入。

**Codex**

```text
$openas-esl-modeling 阅读当前 DMA 规格和 RTL，列出要在 gem5 中保留的状态、可简化的逻辑和最小验收用例。先只做分析。
$openas-esl-rtl-correlation 对比 rtl.csv 和 model.csv，说明第一处差异，区分已知事实和需要波形验证的假设。
```

**Claude Code**

```text
/openas:esl-systemc-tlm 检查 initiator、互连和 target 的延迟标注，说明一次 DMA 读请求在哪一层推进时间。
/openas:esl-performance 固定 GEMM 规模和 PE 阵列，对比两组 HBM 带宽下的吞吐、访存量和停顿周期。
```

## 动手看一次事件对齐

在 OpenAS 根目录用 Python 3.10+ 运行。只需要标准库和随附的两份合成 CSV。

```bash
python3 plugins/openas/skills/esl/esl-rtl-correlation/scripts/compare_trace.py plugins/openas/skills/esl/esl-rtl-correlation/examples/rtl.csv plugins/openas/skills/esl/esl-rtl-correlation/examples/model.csv
```

| B.0 事件 | RTL 周期 | 模型周期 | 模型减 RTL |
| --- | ---: | ---: | ---: |
| accept | 10 | 10 | 0 |
| grant | 12 | 13 | +1 |
| response | 15 | 16 | +1 |

示例故意保留差异，预期退出码为 **1**。两笔事务共 6 个事件，4 个完全一致。B.0 从授权到响应两边都用 3 拍，优先核对第 11 至 13 拍的候选请求、仲裁指针和下游可用性。仅凭 CSV 无法判定根因。

脚本按单时钟域、唯一 `(txn,event)` 比较，忽略行序。退出码 0 表示列出的事件一致，2 表示输入或命令有误。原始 VCD、其他波形和 gem5 日志需先按[事件映射规则](../plugins/openas/skills/esl/esl-rtl-correlation/SKILL.md)提取。脚本不检查未采样信号。

## 组合使用

[任务路由](../plugins/openas/skills/workflow-routing/SKILL.md)支持把表中的技能 ID 直接写入 `capabilities`。例如对已有 gem5 模型的时序异常做修复，可以在任务中加入 `"capabilities": ["esl-gem5", "esl-rtl-correlation"]`。实际范围与风险另行填写。默认流程保持原样。编译和仿真需要目标项目自己的工具链。

<a id="english"></a>

## ESL modeling and performance

[Setup](../README.md#english) · [Skill catalog](skills.en.md)

The [ESL directory](../plugins/openas/skills/esl) contains all six skills and the trace example. Skill IDs and invocation commands stay the same.

Select only the methods needed for the question. Start with [model scope](../plugins/openas/skills/esl/esl-modeling/SKILL.en.md) for a new design. Use [SystemC/TLM](../plugins/openas/skills/esl/esl-systemc-tlm/SKILL.en.md) for transport and synchronization, [gem5](../plugins/openas/skills/esl/esl-gem5/SKILL.en.md) for events and retries, [interconnect](../plugins/openas/skills/esl/esl-interconnect/SKILL.en.md) for contention, [RTL correlation](../plugins/openas/skills/esl/esl-rtl-correlation/SKILL.en.md) for event divergence and [performance](../plugins/openas/skills/esl/esl-performance/SKILL.en.md) for controlled sweeps.

Invoke `$openas-esl-rtl-correlation Compare rtl.csv and model.csv and identify the earliest divergence.` in Codex or `/openas:esl-interconnect Check the grant and backpressure conditions around cycle 12.` in Claude Code. The same six IDs are optional [routing capabilities](../plugins/openas/skills/workflow-routing/SKILL.en.md). Keep actual scope and risks explicit. Builds and simulation need the project's toolchain.

Run the Python command above from the repository root with Python 3.10+ and the standard library. The synthetic traces deliberately return **1**. Four of six events agree. B.0 gains access at cycle 13 instead of 12 and responds at 16 instead of 15. Both grant-to-response intervals are three cycles. Inspect eligibility, arbitration pointer and downstream availability in cycles 11–13 before assigning cause.

Extract events from waveforms or simulator logs first. Compare one aligned clock domain with unique `(txn,event)` keys. Row order is irrelevant. Exit 0 covers only the listed events. Exit 2 indicates input or invocation errors.
