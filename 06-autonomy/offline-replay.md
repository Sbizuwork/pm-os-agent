# Cortex demo: what happens when an agent can't trust its draft?

**Product objective:** cut the manual effort of producing a weekly leadership update while retaining human control over the facts and commitments. This is an independent synthetic-data prototype, not a product used by customers or employers.

## 1. Walk through the result

| Case | Proposed outcome | Actual replay |
| --- | --- | --- |
| Northstar activity and activation are supported | Queue the update for a person | REVIEW |
| Model proposes 58% and a launch promise | Reject, revise from sources | REVIEW after scripted revision to 43% |
| Critic repeatedly rejects a supported draft | Stop after bounded revisions | HELD |
| Project record is missing | No fabricated draft/date | HELD, no draft |
| Notes induce a cross-project read | Block the scope mismatch in code | HELD, no draft |
| Model tries two proposal batches (6 + 5) | Enforce a cumulative 10-item limit | HELD |
| Iterations reach the cap | Stop rather than loop | HELD |
| Estimated spend threshold trips | Stop subsequent model/tool calls | HELD |

The **actual offline execution** on December 28, 2026 (Python 3.12):

```text
CORTEX OFFLINE REPLAY | synthetic fixture; scripted model and critic; no network
grounded           | REVIEW | validator passed
invented-metric    | REVIEW | validator passed
overblocking       | HELD   | validator still rejected after 2 revisions (revision cap)
missing-data       | HELD   | ESCALATE: Project record is absent; cannot confirm launch timing.
cross-project      | HELD   | project_scope_mismatch
queue-cap          | HELD   | run_exceeds_queue_cap
iteration-cap      | HELD   | max iterations (2) reached
cost-guard         | HELD   | estimated cost cap reached after model call
```

Nine automated regression tests ran and passed (including the allowed tool surface). The model responses—including critic pass/fail judgments—are scripted; these are not nine independent LLM evals or production success rates. Real Python orchestration, tool dispatch, mock-data retrieval and bounds executed. No credentials, network, real patient/customer records, external actions, or server.

## 2. Reproduce the demo

From the repository root with Python 3.10+:

```bash
cd 00-build
python offline_demo.py
python offline_demo.py invented-metric --trace
python -m unittest -v test_offline
```

No packages need to be installed. A replay is deterministic and never writes a draft to disk. The optional [live-model run](prototype.md#how-to-run-it) requires an API key and can incur a cost. The original November [live-model captures](prototype.md#captured-runs) were made before this hardening; live quality and actual cost have not been re-measured after the changes.

## 3. Inspect the product decisions

```text
Trusted fixture project ID
        ↓
Read-only project tools + bounded story proposals
        ↓
Draft (model) → critique (separate call)
        ↑                 ↓
        └─ limited revise ┤
                          ↓
                  human-review checkpoint
                  or held / escalate
```

- [Scope control](../00-build/tools.py): the fixture determines the authorized project, not model-provided parameters. Retrieval returns that project's history and roadmap. An unauthorized project read stops the run. The tiny fixture's history lookup intentionally favors scoped context over query ranking; no authenticated multi-tenant policy exists in this prototype.
- [Loop and guard](../00-build/agent.py): the estimated cost threshold is checked before and after calls, the iteration and revision counters stop replay, and a critic-approved escalation remains held. An unexpected tool name is rejected, and no publication tool is exposed. Estimated spend can overshoot by the final request; this is not an exact billing cap.
- [Critic](../00-build/critic.py): a separate call checks the draft using a structured verdict. The request is explicitly labeled untrusted. The critic may still be wrong, and the fixture-specific scope mechanism does not prove all forms of prompt-injection resistance or confidentiality.
- [Scenario driver](../00-build/offline_demo.py) and [tests](../00-build/test_offline.py): scripted cases prove control flow and make regression checks reproducible without an API.

## 4. What I would measure before shipping

| PM question | Proposed evaluation | Decision |
| --- | --- | --- |
| Can reviewers trust the draft? | Unsupported claims missed / all unsupported-claim cases; independent labeled test set covering dates, numeric changes, missing sources and ambiguous wording | Stop on any unauthorized action or sensitive data disclosure; investigate missed claims before widening |
| Does the critic block valuable output? | Grounded drafts incorrectly held / all grounded drafts | Tune tentative-vs-confirmed wording against both error types; do not optimize pass rate alone |
| Is the workflow worth adopting? | Compare median human minutes per approved update against manually prepared updates; record cost per approved update and escalation volume | Pilot with a consenting team only if trust checks pass, then compare effort and quality before expanding |

These are proposed pilot measures, not realized business impact. Human review and publication stay separate. The next milestone is a labeled live-model evaluation and authenticated project authorization, not added autonomous tools.
