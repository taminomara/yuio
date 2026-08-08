# Team Findings: yuio AI Skill Delivery

This file records every finding raised by the review team for yuio AI Skill Delivery, and how each was resolved. Behavioral outcomes live in [../feature-specification.md](../feature-specification.md); decisions the findings affected live in [decision-log.md](decision-log.md); load-bearing mechanics live in [feature-technical-notes.md](feature-technical-notes.md).

Reviewers: `junior-developer` (hidden assumptions in the pointer→resolve chain) and `edge-case-explorer` (install/check/resolve failure surface). Both reviewed the same draft; overlapping findings are merged below. All findings were resolved by evidence and design reasoning; none required user judgment, though the two most material changes (F1, F3) are surfaced to the user for conscious acceptance.

## Major findings

### F1: Ownership of the installed skill's activation metadata was unassigned

- **Agent:** junior-developer (decision-blocker)
- **Finding:** Under resolve-indirection the guidance is not in the installed file, but that file is exactly what the host tool reads to decide whether to activate the skill on a yuio task, so it must carry a name and a triggering description. Neither this spec nor the content spec assigned who authors that metadata; if unassigned, the installed skill may never fire, defeating the feature.
- **Resolution:** Added a decision that the installed skill is a bundled pointer authored by the content feature and shipped inside yuio; install writes it verbatim rather than generating its text. This keeps activation-trigger authorship with the content feature (which already owns the activation decision) and makes install a writer, not an author.
- **Resolved by:** evidence (design reasoning consistent with D2 and the content spec's activation decision)
- **Affected decisions:** D13 (new)
- **Affected tech-notes:** —
- **Changed in spec:** Outcome, Actors and Triggers, Primary Flow, Coordinations, Out of Scope, Open Items

### F2: resolve's machine-output contract was unspecified

- **Agent:** junior-developer, edge-case-explorer
- **Finding:** resolve is the sole channel by which the assistant learns the guidance location, but the spec described its output symmetrically with the human-facing operations and never required success output to be unambiguously just the path, or failures to be distinguishable from success. An implementation could decorate stdout or leave errors on the same channel, and the assistant would ingest a message as a path.
- **Resolution:** Made resolve emit the guidance-index location as its sole machine-readable success output, with failures reported distinguishably (including by exit status). Captured in the decision on what resolve returns and in the Edge Cases and User Interactions sections.
- **Resolved by:** evidence
- **Affected decisions:** D11
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Edge Cases and Failure Modes, User Interactions

### F3: check gave a false green — present file did not mean deliverable guidance

- **Agent:** junior-developer, edge-case-explorer
- **Finding:** check confirmed only that the pointer file was present and current, so it passed while resolve could still return nothing (a later yuio downgrade or a broken bundle), and while the installed skill was itself stale or hand-edited. The definition-of-done check provided was materially weaker than the stated Outcome. (The junior-developer also raised the mirror concern that a pointer-only check might be YAGNI; strengthening it, rather than deferring, answers both.)
- **Resolution:** Strengthened check to also confirm resolve succeeds for the installed yuio and to detect a skill that differs from the current bundled form (stale or hand-edited), while stating plainly the two things it cannot observe — host activation and whether the assistant runs resolve. This gives a green check real meaning without overclaiming end-to-end delivery.
- **Resolved by:** evidence
- **Affected decisions:** D6
- **Affected tech-notes:** —
- **Changed in spec:** Outcome, Alternate Flows and States, Edge Cases and Failure Modes, User Interactions

### F4: How the assistant knows "the project's interpreter" was unspecified

- **Agent:** junior-developer
- **Finding:** The interpreter decision named the wrong-interpreter failure but not how the assistant identifies the right interpreter, so the failure was merely reported, not prevented — the same silent agent-run failure the decision exists to avoid.
- **Resolution:** The bundled skill's body (authored by the content feature per F1/D13) conveys the project-interpreter requirement to the assistant as prevention, with the clear wrong-interpreter failure kept as a backstop.
- **Resolved by:** evidence
- **Affected decisions:** D12, D13
- **Affected tech-notes:** —
- **Changed in spec:** Actors and Triggers, Primary Flow

### F5: install had no defined behavior when it must prompt but cannot

- **Agent:** junior-developer, edge-case-explorer
- **Finding:** install commits to asking for the target when no flag is given, but never states what happens where asking is impossible (CI, a script, an assistant bootstrapping the skill). Codebase evidence confirms yuio's interactive prompt raises a user-facing error non-interactively when no default is supplied (`yuio/io.py:1527`), so this is a real unhandled path.
- **Resolution:** install stops with a clear "target required" message in a non-interactive context rather than hanging or failing with a raw error.
- **Resolved by:** evidence (codebase-grounded)
- **Affected decisions:** D5
- **Affected tech-notes:** —
- **Changed in spec:** Primary Flow, Edge Cases and Failure Modes

### F6: check's target acquisition was undefined for its own CI use case

- **Agent:** edge-case-explorer
- **Finding:** check is meant to run in CI (non-interactive), yet nothing stated how it learns the target directory; if it silently inherited install's prompt-on-omission behavior it would break in exactly the context it is built for.
- **Resolution:** check requires the target to be given and fails clearly when it is not; it never prompts or hangs non-interactively.
- **Resolved by:** evidence
- **Affected decisions:** D5, D6
- **Affected tech-notes:** —
- **Changed in spec:** Alternate Flows and States, Edge Cases and Failure Modes

### F7: A present-but-broken guidance index had no defined behavior

- **Agent:** edge-case-explorer
- **Finding:** The edge table covered a yuio too old to carry a bundle, but not a current yuio whose bundle exists while its index is missing, empty, or unreadable — a distinct, plausible failure flagged as a live cross-feature risk by OI-1.
- **Resolution:** resolve reports guidance unavailable (the same observable outcome as a too-old yuio) and never returns a location it has not confirmed points at a readable index. Recorded against the open item on the index contract.
- **Resolved by:** evidence
- **Affected decisions:** D11
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes, Open Items

### F8: resolve had no defined behavior when it cannot prepare the location

- **Agent:** edge-case-explorer
- **Finding:** The materialization edges assumed preparation could succeed; a location that is unwritable or absent (sandboxed CI, restricted agent sandbox) was uncovered.
- **Resolution:** resolve reports a clear failure distinct from "guidance unavailable" and from a cleared location, and returns nothing.
- **Resolved by:** evidence
- **Affected decisions:** —
- **Affected tech-notes:** T1
- **Changed in spec:** Edge Cases and Failure Modes

### F9: The concurrent-resolve edge was framed by mechanic, not behavior, and missed interruption

- **Agent:** junior-developer (YAGNI candidate), edge-case-explorer
- **Finding:** The draft committed to concurrent-writer convergence (a concurrency-hardening claim) while the simpler, load-bearing property — never expose a partial location — also covered interruption and a cleared location. The junior-developer flagged the concurrent-writer framing as exceeding its evidence; the edge-case-explorer showed partial state is the real risk.
- **Resolution:** Replaced the mechanic-specific claim with a mechanic-independent commitment: resolve never exposes a partially-prepared location; repeat, interrupted, and simultaneous preparations yield a complete location or a clear failure. The technical note carries the "materialize then atomically move into place" mechanic that realizes it.
- **Resolved by:** evidence
- **Affected decisions:** —
- **Affected tech-notes:** T1
- **Changed in spec:** Edge Cases and Failure Modes

### F10: Unwritable / non-directory target and atomic creation were only in prose

- **Agent:** edge-case-explorer
- **Finding:** The "unwritable target" case and the "no partial artifact" guarantee were asserted only in User Interactions prose, not as testable edge rows; "target path is a file, not a directory" and partial directory creation were uncovered.
- **Resolution:** Promoted to explicit edge rows: a non-directory or unwritable target stops with a clear message and no partial artifact; directory creation is all-or-nothing.
- **Resolved by:** evidence
- **Affected decisions:** D5
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes

### F11: check's detection of a hand-edited skill was unspecified

- **Agent:** edge-case-explorer, junior-developer
- **Finding:** A developer editing the generated skill by hand (common despite the "generated artifact" intent) had no defined check behavior, and the basis for check's "current vs outdated" judgment was asserted but never defined.
- **Resolution:** Folded into check's definition (F3/D6): any deviation from the current bundled form — hand edit or version skew — is reported as not current, distinguishing "never installed" from "installed but stale or modified."
- **Resolved by:** evidence
- **Affected decisions:** D6
- **Affected tech-notes:** —
- **Changed in spec:** Edge Cases and Failure Modes

### F12: Editable/development installs read as an unhandled third case

- **Agent:** edge-case-explorer
- **Finding:** The binary "source install / wheel install" framing could be read as excluding editable/development installs — a common case, including yuio's own dev loop — though the real determinant is whether a usable on-disk path exists.
- **Resolution:** Restated the split behaviorally as "a real on-disk path is available or not," putting source and editable installs on the direct-path branch. Updated the decision and the technical note.
- **Resolved by:** evidence
- **Affected decisions:** D3
- **Affected tech-notes:** T1
- **Changed in spec:** Primary Flow, Edge Cases and Failure Modes

## Minor edits

- F13: Softened the Outcome's absolute "always works from matching guidance" to the conditional it actually is (holds when the host activates the skill and the assistant runs resolve) — junior-developer — Outcome.
- F14: install feedback now states the developer owns whether the target is a directory their tool reads, since install cannot confirm it — junior-developer — Primary Flow, User Interactions.
- F15: Made explicit that host discovery/activation of the written skill is outside the command's control — junior-developer — Coordinations, Out of Scope.
- F16: Trimmed Primary Flow's narration of how the assistant navigates topics (the content feature's progressive-disclosure behavior) to avoid the two specs drifting — junior-developer — Primary Flow.
- F17: Tightened Primary Flow's "stable location tied to that yuio version" toward observable terms, leaving the version-keyed materialization mechanic to the technical note — junior-developer — Primary Flow.

## Handoffs noted (not run under the small-feature team cap)

The junior-developer suggested three specialist handoffs; each concern was resolved behaviorally here, with the deeper mechanic left to `plan-implementation`:
- Install-flow feedback (user-experience-designer) — addressed by F14 (developer owns target correctness).
- What a CI gate can assert (devops-engineer) — addressed by F3 (check's stated limits: it cannot confirm host activation or that the assistant runs resolve).
- Concurrent-resolve safety (concurrency-analyst) — addressed by F9 as a behavioral no-partial-state commitment; the atomic-move mechanic is a `plan-implementation` concern (T1).

The deferrals in the spec's `## Deferred (YAGNI)` section were reviewed and found sound; the copy-fallback reopen trigger was widened to include a host that gates command execution behind per-task human approval (junior-developer's willingness-vs-capability point).
