---
name: esl-systemc-tlm
description: "实现或检查 SystemC TLM-2.0 事务模型，排查 LT/AT 延迟、负载生命周期和时间解耦问题。 / Implement or review SystemC TLM-2.0 transport, payload lifetime, LT/AT timing and temporal decoupling."
---

中文 | [English](SKILL.en.md)

遵循[语言约定](../../../references/language.md)、[证据规则](../../../references/evidence-policy.md)和[项目约束](../../../references/project-context.md)。在已授权范围内工作，只读任务只交付分析。

# SystemC 事务建模

从构建配置确认 SystemC 版本、时间分辨率、模块绑定和现有测试台。按项目版本查阅 [Accellera 资料](https://www.accellera.org/downloads/standards/systemc)。为 initiator、互连和 target 分别写出谁持有数据、谁推进时间、谁报告错误。

1. 检查 socket、地址转换、读写方向、长度、byte enable、streaming width 和响应状态。用已知字节序列验证写后读、边界跨越和非法访问。对未支持的操作显式返回适用错误。
2. LT 路径追踪每层 `b_transport` 的入参延迟、实际等待和返回延迟。一段服务时间只消费一次。例如纯标注模式下，传入 3 ns，目标增加 5 ns，返回 8 ns。若本地时钟已含 3 ns，更新到 8 ns，避免再累加 8 ns。
3. AT 路径记录 `nb_transport_fw/bw` 的事务、方向、phase、delay 和返回状态。按基础协议核对 BEGIN_REQ、END_REQ、BEGIN_RESP、END_RESP 及合法短路径。处理 ACCEPTED、UPDATED 和 COMPLETED 的不同后续动作，检查请求与响应互斥。异步处理期间保持 payload、数据缓冲和扩展有效，完成后再释放。非阻塞回调通过事件安排后续工作，避免阻塞等待。
4. 启用 quantum keeper 时分开记录内核时间和本地偏移，核对同步点和共享资源可见性。缩小 quantum 重跑双发起方用例，若顺序或结果改变，先检查同步与竞争假设。

交付绑定图或连接表、单笔时间账、并发记录、构建和测试命令。检查每笔被接收的请求按约定结束一次，结束后无意外在途项。未能编译时列出依赖缺口，区分代码检查与仿真证据。
