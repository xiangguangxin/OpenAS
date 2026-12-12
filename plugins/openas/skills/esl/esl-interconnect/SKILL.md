---
name: esl-interconnect
description: "建立 AXI、DMA 或 NoC 互连竞争模型，检查轮询仲裁、FIFO、VC、credit、背压与公平性。 / Model AXI, DMA and NoC contention, round-robin arbitration, FIFOs, virtual channels, credits and fairness."
---

中文 | [English](SKILL.en.md)

遵循[语言约定](../../../references/language.md)、[证据规则](../../../references/evidence-policy.md)和[项目约束](../../../references/project-context.md)。在已授权范围内工作，只读任务只交付分析。

# 互连竞争与流控

画出请求、数据、响应和反向流控路径。逐跳记录传输单位、每拍容量、队深、延迟、可并发数量和释放条件。区分首笔延迟与连续两次服务的最小间隔。

- AXI 按实际使用的 AW、W、B、AR、R 分开记录握手，采样沿 VALID 和 READY 同时成立才计传输。跟踪 burst、末拍、ID 顺序和响应归属。地址获准不代表整笔写已完成。
- NoC 按 message、packet、flit 明确切分规则。分开记录协议 vnet 与端口 VC 分配，沿输入缓存、交换仲裁、交叉开关、链路和下游缓存追踪同一 flit。追溯反向 credit 的生成与生效周期。
- 仲裁先筛选有数据、路由匹配且资源可用的候选，再按策略选择。记录轮询指针在选择、握手还是整包完成时更新。给出同拍入队与出队可见性、停顿时授权是否保持和复位初值。

先算可复核的小例子。两个入口持续可用，单出口每拍接受一笔，A 优先，按成功握手轮转，停顿保持选择。第 0 至 3 拍 READY 为 1、0、1、1，实际传输依次为 A、空、B、A。更换策略后重算预期。

交付逐拍候选、选择、握手、占用量与指针表。检查队列守恒、容量边界、无重复和排空后 credit 恢复。依次测单源、双源、热点、长阻塞与解除，按源报告成功数和最长合格等待。没有持续可服务条件时，不承诺有限等待上界。
