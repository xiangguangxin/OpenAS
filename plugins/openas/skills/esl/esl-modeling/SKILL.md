---
name: esl-modeling
description: "从硬件规格或 RTL 提取电子系统级（ESL）模型边界、精度和验收条件，用于建模方案设计与任务分解。 / Define electronic system-level model scope, timing fidelity and acceptance criteria from hardware specifications or RTL."
---

中文 | [English](SKILL.en.md)

遵循[语言约定](../../../references/language.md)、[证据规则](../../../references/evidence-policy.md)和[项目约束](../../../references/project-context.md)。在已授权范围内工作，只读任务只交付分析。

# ESL 建模入口

先写清模型要回答的一个问题，例如“两个 DMA 共享一个出口时，增加队深能否提高有效带宽？”定位规格版本、RTL 顶层、现有模型入口、工作负载和参考数据。把每条结论标为规格要求、实现观察或建模假设。规格与 RTL 冲突时保留双方位置和影响。

## 确定可观测行为

1. 沿一笔请求从接收到完成，列出端口方向、位宽、时钟与复位、事务 ID、顺序约束、错误返回和状态变化。区分请求发出、实际接收、发放和完成。
2. 按问题选精度。功能模型核对结果和副作用。LT 估计累计时间。AT 表示事务阶段、并发和资源占用。逐周期目标需另定义采样沿、状态更新顺序和每拍比较点。允许不同模块采用不同精度，写清边界转换。
3. 建表记录“规格或 RTL 位置 | 模型状态/参数 | 单位和默认值来源 | 观测点 | 验收用例”。例如共享出口要表示每路 FIFO、仲裁指针和下游可用性。若忽略数据内容，说明哪些正确性问题无法判定。

## 按交付选技能

- 实现事务接口用 [SystemC/TLM](../esl-systemc-tlm/SKILL.md)，扩展架构模拟器用 [gem5](../esl-gem5/SKILL.md)。沿用项目已有框架。
- 研究仲裁与流控用 [互连建模](../esl-interconnect/SKILL.md)，定位时序差异用 [RTL 对齐](../esl-rtl-correlation/SKILL.md)，量化优化收益用 [性能实验](../esl-performance/SKILL.md)。

先手算空载单笔，再测连续流、双源竞争、下游阻塞后恢复和有在途请求的复位。交付模型边界表、假设、最小用例和判据。缺基准时列出需要采集的信号与最小激励，明确尚未验证的精度。
