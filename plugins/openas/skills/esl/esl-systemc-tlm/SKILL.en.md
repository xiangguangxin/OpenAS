---
name: esl-systemc-tlm
description: "Implement or review SystemC TLM-2.0 transport, payload lifetime, LT/AT timing and temporal decoupling."
---

[中文](SKILL.md) | English

Follow the [language](../../../references/language.md), [evidence](../../../references/evidence-policy.en.md) and [project](../../../references/project-context.en.md) policies. Stay within authorization and keep read-only requests analytical.

# SystemC transaction modeling

Identify the SystemC version, time resolution, bindings and testbench from the build. Consult [Accellera resources](https://www.accellera.org/downloads/standards/systemc) for that version. Assign data ownership, time advancement and error handling to each initiator, interconnect and target.

1. Check sockets, address translation, command, length, byte enables, streaming width and response status. Exercise write/readback with known bytes, boundary crossings and invalid accesses. Return suitable errors for unsupported operations.
2. Trace incoming delay, actual waits and outgoing delay through each LT `b_transport` call. Charge each service interval once. With pure annotation, 3 ns in plus 5 ns service gives 8 ns out. Set a local offset already at 3 ns to 8 ns instead of adding another 8 ns.
3. Trace transaction, direction, phase, delay and return status for AT `nb_transport_fw/bw`. Check BEGIN_REQ, END_REQ, BEGIN_RESP, END_RESP and legal shortcuts against the base protocol. Handle ACCEPTED, UPDATED and COMPLETED transitions and request/response exclusion. Keep payload, buffers and extensions alive through asynchronous completion. Schedule deferred work via events and keep nonblocking callbacks free of blocking waits.
4. With a quantum keeper, log kernel time and local offset separately. Check synchronization and shared-resource visibility. Repeat a two-initiator run with a smaller quantum and investigate ordering or result changes.

Deliver bindings, one transaction timeline, concurrency traces and build/test commands. Check one contractual termination per accepted request and no unexpected outstanding work after drain. If builds are blocked, list missing dependencies and label inspection separately from simulation.
