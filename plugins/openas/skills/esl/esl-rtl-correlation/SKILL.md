---
name: esl-rtl-correlation
description: "用 RTL 与 ESL 事件轨迹做逐周期对齐，定位首个分歧、事件缺失、数值错误或时序偏移。 / Correlate RTL and ESL event traces by cycle to locate the earliest divergence, missing events, value errors or timing skew."
---

中文 | [English](SKILL.en.md)

遵循[语言约定](../../../references/language.md)、[证据规则](../../../references/evidence-policy.md)和[项目约束](../../../references/project-context.md)。在已授权范围内工作，只读任务只交付分析。

# RTL 与模型对齐

固定 RTL 和模型版本、配置、激励、随机种子、初始状态与观测窗口。定义时钟域、采样沿、复位释放后的共同零点、信号更新前后和 X/Z 处理。区分信号逐拍、事务事件逐拍和统计误差三个目标。只有汇总计数时只能做统计比较。

1. 建立“RTL 信号及条件 | 模型回调及条件 | 唯一事务键 | 比较字段”映射。按相同条件提取接收、仲裁成功、出队和响应。用端口、ID、复用序号和 beat 标识区分并发事件。不能把不同顺序的日志按行强行配对。
2. 每次只比较一个已对齐时钟域。导出 UTF-8 CSV，表头严格为 `cycle,txn,event,value`。cycle 是非负十进制整数，其他字段是非空原文，值需预先统一进制、位宽和大小写。每侧 `(txn,event)` 必须唯一，给重复阶段加有依据的序号。保留原始 trace 和转换依据。
3. 在本技能目录运行以下只读示例，实际使用时替换两个输入。脚本将两份事件表读入内存，大文件先按相同窗口截取并检查两端边界。

```bash
python3 scripts/compare_trace.py examples/rtl.csv examples/model.csv
```

退出码 0 表示所列事件完全一致，1 表示存在差异，2 表示输入或调用有误。按两侧较早周期再按事务与事件名选择首个差异，同拍内不比较日志顺序。missing 和 extra 以 RTL 为基准，周期差为模型减 RTL，同一事件可同时计入周期与数值差异。示例中 B.0 的 grant 在第 12 拍和第 13 拍出现，响应也晚一拍。

从首个差异往前追最后一致状态，对照入队、指针、可用 credit 和背压，缩小到最小激励。用新负载复验推断，禁止为通过检查随意平移时间轴。交付差异摘要、前后状态、根因证据或待证假设。缺共同锚点时报告不可比较。事件一致仅覆盖所选观测点，无法证明全部信号等价。
