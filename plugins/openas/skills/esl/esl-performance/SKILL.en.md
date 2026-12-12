---
name: esl-performance
description: "Evaluate simulated CPU, NPU and memory performance with throughput, bandwidth, utilization, Roofline bounds and controlled parameter sweeps."
---

[中文](SKILL.md) | English

Follow the [language](../../../references/language.md), [evidence](../../../references/evidence-policy.en.md) and [project](../../../references/project-context.en.md) policies. Stay within authorization and keep read-only requests analytical.

# ESL performance and design exploration

State the decision, metrics and correctness tolerance. Record configuration, clocks, input, seed, warmup, window boundaries, drain policy and treatment of in-flight work. Separate host runtime from simulated time. Check outputs before comparing performance.

## Normalize metrics

- For a fixed clock divide measured cycles by Hz for simulated seconds. Sum intervals for varying frequencies. Divide completed work by simulated seconds for throughput. For CPU IPC divide retired instructions by the specified core cycles over the same window.
- Identify link and direction. Separate useful from transferred bytes. For decimal GB/s divide bytes by simulated seconds and 10^9. Separate average and peak bandwidth, queueing, service and end-to-end latency.
- For dense M×K by K×N GEMM, counting a MAC as two floating-point operations gives the conventional 2MKN FLOP. List padding and recomputation separately. Divide work by actual bytes at the chosen level for arithmetic intensity AI. Bound performance by min(peak at matching precision, bandwidth ceiling at that level × AI). Match all counting conventions.

For M=N=K=64 and 32768 B transferred, AI is 16 FLOP/B. At 8 GB/s and 256 GFLOP/s peak the bound is 128 GFLOP/s. A bound alone cannot establish the bottleneck.

## Test hypotheses

Keep workload fixed and sweep one factor such as HBM bandwidth, queue depth or array size. Inspect throughput, occupancy, stall causes, useful PE utilization and tail latency together. If doubling bandwidth leaves throughput unchanged, check request concurrency and upstream supply. Report distributions across seeds for stochastic loads. Mark missing counters or zero denominators as unavailable.

Deliver configuration differences, reproduction commands, raw counters, calculations and limits. Hold out workloads from calibration. Report absolute error and relative error for nonzero references. Without independent references report only trends within the model.
