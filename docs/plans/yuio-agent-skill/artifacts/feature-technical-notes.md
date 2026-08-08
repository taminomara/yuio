# Feature Technical Notes: yuio Agent Skill

Behavioral statements live in [../feature-specification.md](../feature-specification.md); this file captures the load-bearing mechanics behind those behaviors for the implementation stage.

## T1: Progressive disclosure keeps agent context focused

- **Context:** The Primary Flow commits to the agent receiving a *compact* core immediately and pulling *only* the topic knowledge a task needs, "so its working context stays focused." That behavioral commitment is only correct because of the loading mechanic below — without it, the core would either omit the routing an agent needs or flood the context with the whole API surface. The same mechanic underlies the multi-topic alternate flow's co-residence concern: facts pulled early can be displaced from a bounded context before a later integration step needs them.
- **Technical detail:** Use the three-level skill loading architecture. Level 1 (always-loaded description) carries only trigger/scope signal. Level 2 (loaded on activation) is the compact core — foundational concepts, the routing guide, the cross-cutting traps, and the module-location facts — kept lean (the guidance treats ~500 lines as a ceiling, not a target). Level 3 (loaded on demand) holds the per-topic knowledge, grouped by cluster, each pulled only when a step references it. Domain knowledge (the topic catalogs, trap list, cheat sheet, idioms) belongs at Level 3, not in the core. This mechanic comes from the skill-building guidance (`progressive-disclosure.md`), not from any code in this repo, so it is recorded here for the implementation stage.
- **Supports decisions:** D1, D11
- **Driven by findings:** —
- **Referenced in spec:** Primary Flow, Alternate Flows and States
