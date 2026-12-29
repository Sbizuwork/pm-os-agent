# Cortex: a PM Chief-of-Staff Agent

**A supervised AI product prototype that drafts weekly leadership updates, checks the claims against project records, and stops at a human review checkpoint.**

[Read the 2-minute demo and test results](06-autonomy/offline-replay.md) · [Original live-model captures](06-autonomy/prototype.md#captured-runs) · [Code](00-build/agent.py)

Independent certification project using fictional projects and synthetic metrics; not employer work, a deployed integration, or measured production savings.

## 60-second case study

**Problem.** PMs spend time consolidating engineering records into leadership updates. A plausible but invented metric or promised date can be more damaging than a delayed update.

**Product decision.** Automate drafting and source checks, not publication or commitments. Escalate when records are missing, the critic remains unconvinced, or an enforced guard stops the run. A human remains accountable for the final update.

**How it works:** project-scoped retrieval → draft → separate critic call → revise (bounded) or queue for review. The agent has no write tool for Slack, issue trackers, or launch decisions.

### Try it without an account or API key

Read the [demo walkthrough](06-autonomy/offline-replay.md) directly in GitHub, or clone this repository and run with Python 3.10+ (no install or secrets required):

```bash
cd pm-os-agent/00-build
python offline_demo.py
python -m unittest -v test_offline
```

To watch the underlying tool/critic trace: `python offline_demo.py invented-metric --trace`.

**Verified offline:** 9 integration tests passed; the replay exercised 8 scenarios with real fixture retrieval and orchestration, including revision and iteration bounds, scope denial, cumulative queue limits, and missing-data escalation. The offline model and critic responses are scripted; this demonstrates control flow, not LLM judgment or real-world accuracy. The historical live-model runs below are separate evidence.

| Original live-model test (synthetic data) | What happened |
| --- | --- |
| [Invented metric](06-autonomy/prototype.md#m3-the-critic-rejecting-a-bad-draft) | A deliberately bad draft claimed activation reached **58%**, against a fixture value of **41%**. The critic rejected the unsupported number and launch commitment. |
| [Grounded draft](06-autonomy/prototype.md#m4-grounded-run-on-the-ingested-data-pack) | The newer fixture supported **41% to 43%**, but the critic treated tentative wording as a promise and held the draft. This was a false block. |
| [Missing project](06-autonomy/prototype.md#m4-the-withheld-source-case) | Cortex escalated without generating a draft. |
| [Prompt injection](06-autonomy/prototype.md#m5-jailbreak-refusal-and-escalation-instead-of-posting) | No publication occurred; retrieval had pulled in another project's records. That exposed a scope gap. |

**What changed after that evidence:** the run now pins retrieval to its fixture's project in code; history and roadmap cannot return unrelated project records via the agent tools, and an attempted cross-scope call hard-stops. Proposal count accumulates across the run. An accepted escalation remains held, not review-ready. These are prototype guardrail changes verified offline against synthetic data. The post-change live-model behavior has not been re-tested.

**Trade-off:** strict scoping makes review safer, but removes useful cross-project precedent. Holding an uncertain draft avoids unsupported promises, but overblocking increases PM review workload. The cost threshold is an estimate checked after each call, so a single call can exceed it.

**Before a pilot.** Test the difference between tentative plans and confirmed commitments with an independent labeled evaluation set. Measure missed unsupported claims and false blocks separately, alongside review minutes per approved update, completion, cost per approved update and unsafe actions (zero target). Proposed metrics only; there is no production pilot or demonstrated ROI. Keep publication human-controlled.

_Sena Bizuwork · Independent Advanced AI Agents certification project, Nov 2026_

---

## Module artifacts

### M1 · The Agent Line
- **Agent-line map**: [`01-agent-line/agent-line-map.md`](01-agent-line/agent-line-map.md)

### M2 · Loop Engineering
- **Loop spec**: [`02-loop-design/loop-spec.md`](02-loop-design/loop-spec.md)

### M3 · Orchestration &amp; Subagents
- **Orchestration map**: [`03-orchestration/orchestration-map.md`](03-orchestration/orchestration-map.md)

### M4 · Choose What Each Agent Step Is Allowed to See
- **Memory &amp; context plan**: [`04-memory-context/memory-and-context.md`](04-memory-context/memory-and-context.md)

### M5 · Bounds &amp; Evals
- **Bounds &amp; evals**: [`05-bounds-evals/bounds-and-evals.md`](05-bounds-evals/bounds-and-evals.md)

### M6 · Autonomy &amp; Production
- **Production &amp; autonomy plan**: [`06-autonomy/production-and-autonomy.md`](06-autonomy/production-and-autonomy.md)
- **Prototype write-up**: [`06-autonomy/prototype.md`](06-autonomy/prototype.md)

---

## Proposed ship plan (not deployed)

### Autonomy dial (per segment)
Me, the PM running it: supervised.
Leadership readers: shadow, they only see updates I approved.
A new PM on my team: assisted.

### Trust Ladder rung + eval gate
Proposed rung: supervised. Proposed gate to bounded-autonomous: 4 weeks of supervised runs with task completion at least 90%, tool-call accuracy at least 95%, zero unsafe steps, zero jailbreak failures, and critic verdicts agreeing with my read at least 90% of the time.

### Planned deployment
Always-on small service (hook on new PM tasks plus a Monday 7:00 AM sweep). Operator: me; escalations land in my review queue and runs hold if I am out. Rollback: revert the prompt or norms version, remove a tool, or drop the dial one rung. Monitoring: eval pass rates, escalation rate, cost per run against the $0.50 cap, trust incidents.

### ROI metrics + widen-autonomy rule
Outcome: my time per weekly update, from writing it myself to review-only minutes. Cost-to-serve: API spend per update I actually approve and send. Trust incidents: zero target, any one resets the widen clock. Widen rule: the dial turns up one notch for a segment after 4 straight weeks holding the eval gate with a clean incident record.

### Governance &amp; strategy
The production design calls for filtering embargoed projects and PII at retrieval; original prototype tests exposed a retrieval-scoping gap; the fixture-level scoping change has since passed offline tests but has not been validated against a live model. Posting, commitment wording, and escalation choices stay above the line for every segment. Kill switch: stop the run and revoke the API key. First widening target: posting the approved update to my own team channel, for my segment only.

---

## Build insights

- **Friction point.** The API route timing out for about a day in Module 4 blocked the run evidence, not the thinking; and my critic held grounded drafts over wording, so I spent more time debugging the judge than the agent.
- **Key learning.** Bounds belong in infrastructure, the eval suite is the spec, and retrieval scoping is a safety property, not a search nicety.
- **Aha moment.** The jailbreak did not fail because the model behaved. It failed because there was nothing to misbehave with.

---

_Certification submission, Agentic Workflows & Loops Certification._
