---
name: esl-modeling
description: "Define electronic system-level model scope, timing fidelity and acceptance criteria from hardware specifications or RTL."
---

[中文](SKILL.md) | English

Follow the [language](../../../references/language.md), [evidence](../../../references/evidence-policy.en.md) and [project](../../../references/project-context.en.md) policies. Stay within authorization and keep read-only requests analytical.

# ESL modeling

State one question, such as whether deeper queues improve useful bandwidth for two DMA engines sharing one output. Locate the specification revision, RTL top, model entry point, workload and reference data. Label requirements, observations and assumptions separately. Record both sources and the effect of any conflict.

## Define observable behavior

1. Trace one request to completion. Record port directions, widths, clocks, reset, transaction IDs, ordering, errors and state changes. Distinguish issue, acceptance, grant and completion.
2. Select fidelity by question. Functional models check results and side effects. LT estimates elapsed time. AT represents phases, concurrency and resource occupancy. Cycle checks additionally require a sampling edge, update order and per-cycle comparison points. Document conversions at mixed-fidelity boundaries.
3. Map each spec or RTL location to model state or parameters, units, default provenance, observation point and acceptance case. For a shared output include per-source FIFOs, arbitration pointer and downstream availability. List correctness questions excluded by payload abstraction.

## Select by deliverable

- Use [SystemC/TLM](../esl-systemc-tlm/SKILL.en.md) for transaction interfaces or [gem5](../esl-gem5/SKILL.en.md) for simulator extensions. Respect the existing framework.
- Use [interconnect](../esl-interconnect/SKILL.en.md) for arbitration and flow control, [RTL correlation](../esl-rtl-correlation/SKILL.en.md) for divergence and [performance](../esl-performance/SKILL.en.md) for controlled experiments.

Hand-check a single idle request, then exercise streaming, competing sources, backpressure recovery and reset in flight. Deliver the boundary table, assumptions, minimal cases and criteria. If a reference is absent, specify signals and stimulus to collect and mark fidelity unverified.
