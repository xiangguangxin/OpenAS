---
name: esl-interconnect
description: "Model AXI, DMA and NoC contention, round-robin arbitration, FIFOs, virtual channels, credits and fairness."
---

[中文](SKILL.md) | English

Follow the [language](../../../references/language.md), [evidence](../../../references/evidence-policy.en.md) and [project](../../../references/project-context.en.md) policies. Stay within authorization and keep read-only requests analytical.

# Interconnect contention and flow control

Trace request, data, response and reverse flow control. Record transfer unit, capacity per cycle, depth, latency, concurrency and release condition at each hop. Separate first-result latency from initiation interval.

- For AXI, trace the applicable AW, W, B, AR and R channels separately. Count transfers only on sampled VALID and READY together. Track bursts, final beats, ID ordering and response ownership. An address grant alone leaves the write incomplete.
- For a NoC define message, packet and flit segmentation. Separate protocol vnets from port VC allocation. Follow one flit through input buffering, switch arbitration, crossbar, link and downstream buffering. Trace credit generation and return visibility.
- Filter for data, matching route and available resources before arbitration. Identify pointer update at selection, handshake or packet completion. Specify simultaneous enqueue/dequeue visibility, stalled grant behavior and reset state.

Hand-check two continuously eligible sources with one transfer per cycle, A first, round robin on successful transfer and stable selection during stalls. For READY values 1, 0, 1, 1 in cycles 0 through 3, transfers are A, idle, B, A. Recompute for other policies.

Deliver per-cycle eligibility, selection, handshake, occupancy and pointer. Check queue conservation, bounds, uniqueness and credit recovery after drain. Test single and dual sources, hotspots, prolonged stalls and recovery. Report service counts and longest eligible wait per source. Bound waiting only under explicit service assumptions.
