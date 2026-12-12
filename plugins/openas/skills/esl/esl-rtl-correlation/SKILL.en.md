---
name: esl-rtl-correlation
description: "Correlate RTL and ESL event traces by cycle to locate the earliest divergence, missing events, value errors or timing skew."
---

[中文](SKILL.md) | English

Follow the [language](../../../references/language.md), [evidence](../../../references/evidence-policy.en.md) and [project](../../../references/project-context.en.md) policies. Stay within authorization and keep read-only requests analytical.

# Correlate RTL and model events

Pin RTL and model revisions, configuration, stimulus, seed, initial state and window. Define domain, sampling edge, common post-reset origin, pre/post-update semantics and X/Z treatment. Separate per-cycle signals, cycle-stamped events and statistical error. Aggregate counters support only statistical comparisons.

1. Map RTL signals and predicates to model callbacks and predicates, unique transaction keys and compared fields. Extract acceptance, successful arbitration, dequeue and response consistently. Include port, ID, reuse sequence and beat where needed. Align concurrent events by identity instead of row position.
2. Compare one aligned domain at a time. Export UTF-8 CSV with exactly `cycle,txn,event,value`. Use nonnegative decimal integer cycles and nonempty literal fields. Normalize radix, width and case before comparison. Require unique `(txn,event)` per side, adding grounded occurrence indices for repeated stages. Preserve raw traces and conversion rules.
3. Run the read-only example from this skill directory and substitute actual inputs as needed. Both event maps reside in memory. For large captures extract corresponding windows and check boundary effects.

```bash
python3 scripts/compare_trace.py examples/rtl.csv examples/model.csv
```

Exit 0 means all listed events agree, 1 indicates differences and 2 indicates input or invocation errors. Select the earliest cycle on either side and break ties by transaction and event name. Ignore row order within a cycle. Count missing and extra relative to RTL. Delta is model minus RTL. A single event can count as both a cycle and value mismatch. In the example B.0 receives its grant at 12 versus 13 and the response is also one cycle late.

Trace back to the last matching state and inspect enqueue, pointer, credits and backpressure. Minimize stimulus and retest on a fresh workload. Avoid arbitrary timeline shifts to obtain a pass. Deliver differences, surrounding state and causal evidence or hypotheses. If anchors are missing report incomparable inputs. Event agreement covers only observed points and cannot prove full signal equivalence.
