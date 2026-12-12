---
name: esl-gem5
description: "开发 gem5 SimObject、跟踪 timing 请求与重试，核查 Ruby/Garnet 配置、事件调度和统计窗口。 / Extend gem5 SimObjects and trace timing retries, Ruby/Garnet wiring, scheduled events and measurement windows."
---

中文 | [English](SKILL.en.md)

遵循[语言约定](../../../references/language.md)、[证据规则](../../../references/evidence-policy.md)和[项目约束](../../../references/project-context.md)。在已授权范围内工作，只读任务只交付分析。

# gem5 模型开发与定位

锁定提交、构建目标、ISA、SE/FS、工作负载、随机种子和输出目录。先复跑最小配置，保留退出原因、[实例配置和统计](https://www.gem5.org/documentation/learning_gem5/part1/gem5_stats/)。以实际实例树核实端口、时钟域、缓存和网络参数，避免只看脚本默认值。

1. 从配置对象追到 Python SimObject 声明、参数与端口、构建注册、C++ 构造和事件回调。新增组件时先验证构建和实例化，再加延迟或队列。沿当前版本[内存接口](https://www.gem5.org/documentation/general_docs/memory_system/)区分 functional、atomic 与 timing 路径。
2. 对 timing 端口分别检查请求和响应。发送被拒时由发送方保留待发包，等待相应 retry 通知，再尝试发送。确认通知前可重入状态已经更新，重试再次被拒也不会丢包、重复完成或重复计数。
3. 记录 tick、时钟域、周期、事件名与事务 ID。固定周期下按本域周期长度和共同起点换算，保留非整拍相位。核对同 tick 事件优先级、重复调度和 drain 后残留。不要直接把 tick 当 cycle。
4. Ruby 路径从控制器消息队列追到 NI，再沿 [Garnet](https://www.gem5.org/documentation/general_docs/ruby/garnet-2/) 的 flit 与 credit 路径定位阻塞。Classic 配置按实际端口追踪。多段 stats 选择与预热、统计重置及结束事件匹配的一段。

交付参数到实例的映射、首笔成功和首次拒绝到恢复的事件序列、复现命令和原始计数器。缺可运行二进制时仅报告静态路径和待验证点。逐拍结论另需[参考对齐](../esl-rtl-correlation/SKILL.md)。
