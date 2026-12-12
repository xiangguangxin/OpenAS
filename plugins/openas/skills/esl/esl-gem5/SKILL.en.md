---
name: esl-gem5
description: "Extend gem5 SimObjects and trace timing retries, Ruby/Garnet wiring, scheduled events and measurement windows."
---

[中文](SKILL.md) | English

Follow the [language](../../../references/language.md), [evidence](../../../references/evidence-policy.en.md) and [project](../../../references/project-context.en.md) policies. Stay within authorization and keep read-only requests analytical.

# gem5 development and diagnosis

Pin revision, build target, ISA, SE/FS mode, workload, seed and output directory. Reproduce a minimal configuration and retain exit cause, [instance settings and statistics](https://www.gem5.org/documentation/learning_gem5/part1/gem5_stats/). Verify actual ports, clock domains, caches and networks in the instantiated configuration.

1. Follow the configuration through Python SimObject declarations, parameters, ports, build registration, C++ construction and event callbacks. Build and instantiate new components before adding timing or queues. Distinguish functional, atomic and timing paths in the version's [memory interface](https://www.gem5.org/documentation/general_docs/memory_system/).
2. Check request and response timing ports separately. On rejection the sender retains the packet until the relevant retry notification. Update state before reentrant callbacks and test repeated rejection for loss, duplicate completion and double counting.
3. Record tick, domain, cycle, event and transaction ID. Convert fixed clocks relative to a shared origin using the domain period and preserve fractional phases. Check same-tick priorities, duplicate scheduling and residual events after drain. Keep ticks distinct from cycles.
4. For Ruby follow controller queues to the NI, then [Garnet](https://www.gem5.org/documentation/general_docs/ruby/garnet-2/) flits and return credits. For Classic follow configured ports. Select the stats dump matching warmup, reset and end markers.

Deliver parameter-to-instance mapping, first success and rejection-to-retry timelines, commands and raw counters. Without a runnable binary report static paths and outstanding checks only. Require [reference correlation](../esl-rtl-correlation/SKILL.en.md) for cycle claims.
