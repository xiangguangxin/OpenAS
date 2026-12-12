---
name: esl-performance
description: "评估 CPU、NPU 和存储层次的仿真性能，计算吞吐、带宽、利用率和 Roofline 上限，设计架构参数对照实验。 / Evaluate simulated CPU, NPU and memory performance with throughput, bandwidth, utilization, Roofline bounds and controlled parameter sweeps."
---

中文 | [English](SKILL.en.md)

遵循[语言约定](../../../references/language.md)、[证据规则](../../../references/evidence-policy.md)和[项目约束](../../../references/project-context.md)。在已授权范围内工作，只读任务只交付分析。

# ESL 性能分析与架构探索

先说明决策、目标指标和可接受的正确性误差。记录配置、时钟、输入、种子、预热、测量起止、是否排空以及跨窗口在途请求的归属。把宿主运行耗时与芯片模拟时间分列，核对输出正确后再比较性能。

## 统一口径

- 固定单时钟时，模拟秒数为测量周期数除以 Hz。变频按区间累加。吞吐为完成工作量除以模拟秒数。CPU IPC 取同一窗口退休指令数除以明确的核心周期数。
- 指定链路和方向，分别统计有效字节和实际传输字节。十进制 GB/s 为字节数除以模拟秒数再除以 10^9。区分平均带宽、峰值、等待时间、服务时间与端到端延迟。
- 对稠密 GEMM，声明一次 MAC 计两次浮点操作时，M×K 与 K×N 相乘的常用工作量为 2MKN FLOP。另列 padding 和重算。以对应层实际传输字节求算术强度 AI，Roofline 上限为 min(同精度计算峰值, 该层带宽上限 × AI)。峰值、带宽与工作量口径要匹配。

例如 M=N=K=64，若该层传输 32768 B，AI 为 16 FLOP/B。带宽上限 8 GB/s、计算峰值 256 GFLOP/s 时，上限为 128 GFLOP/s。此上限不能单独证明瓶颈。

## 验证假设

固定负载，每次只改一个因素，例如 HBM 带宽、队深或阵列规模。联合查看吞吐、队列占用、停顿原因、PE 有效利用率及尾延迟。若带宽翻倍而吞吐不变，检查请求并行度和上游供给。对随机负载报告多种子分布。分母为零或计数缺失时明确标为不可计算。

交付配置差异、复现命令、原始计数、计算过程和结论范围。单独保留未用于校准的负载，报告对参考的绝对误差及非零参考下的相对误差。缺独立参考时只报告模型内趋势。
