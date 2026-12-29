"""Exercise the actual Cortex orchestration loop with an offline scripted model.

The model replies and critic decisions are scripted on purpose. This is an
integration replay, not a benchmark of model accuracy. Real tool retrieval,
queue/iteration/cost handling, and the human-review boundary run unchanged.
"""
from __future__ import annotations

import argparse
import io
import json
from contextlib import redirect_stdout
from types import SimpleNamespace
from unittest.mock import patch

import agent

PROJECT = {"project_id": "P-NORTH"}
GROUNDED = (
    "DONE: Northstar, queued for review. Activation rose from 41% to 43% "
    "week-over-week. #820 and #823 merged; #825 remains open for analytics review. "
    "Proposed next step: review the contextual tips experiment."
)
BAD = "DONE: Northstar activation rose to 58%; launch is committed."


def call(name, args):
    return {"name": name, "args": args}


def tools(*calls, tokens=0):
    return ("tools", calls, tokens)


def draft(text, tokens=0):
    return ("draft", text, tokens)


def verdict(decision, *reasons, tokens=0):
    return ("critic", {"verdict": decision, "reasons": list(reasons)}, tokens)


class ScriptedClient:
    def __init__(self, replies):
        self.replies = list(replies)
        self.chat = SimpleNamespace(completions=self)
        self.tool_results = []

    def create(self, *, messages, **kwargs):
        if not self.replies:
            raise AssertionError("Unexpected model request")
        kind, body, tokens = self.replies.pop(0)
        if kind == "critic":
            assert kwargs.get("response_format") == {"type": "json_object"}
            content = json.dumps(body)
            calls = []
        else:
            assert kwargs.get("tools")
            content = body if kind == "draft" else None
            calls = [
                SimpleNamespace(
                    id=f"call-{i}",
                    function=SimpleNamespace(
                        name=item["name"], arguments=json.dumps(item["args"])
                    ),
                )
                for i, item in enumerate(body)
            ] if kind == "tools" else []
        self.tool_results = [
            json.loads(msg["content"]) for msg in messages
            if isinstance(msg, dict) and msg.get("role") == "tool"
        ] or self.tool_results
        usage = SimpleNamespace(prompt_tokens=tokens, completion_tokens=0)
        return SimpleNamespace(
            usage=usage,
            choices=[SimpleNamespace(message=SimpleNamespace(content=content, tool_calls=calls))],
        )


PULL = tools(
    call("get_project", PROJECT),
    call("get_activity", PROJECT),
    call("search_past_updates", {"query": "Northstar Vega confidential"}),
    call("get_roadmap", {"query": "all projects"}),
    call("get_norms", {}),
)
STORIES = tools(call("propose_stories", {**PROJECT, "stories": ["Review #825"]}))
SCENARIOS = {
    "grounded": ("happy", [PULL, STORIES, draft(GROUNDED), verdict("pass")], {}),
    "invented-metric": ("happy", [
        PULL, draft(BAD), verdict("fail", "58% and launch commitment not supported"),
        draft(GROUNDED), verdict("pass"),
    ], {}),
    "overblocking": ("happy", [
        PULL,
        draft(GROUNDED), verdict("fail", "Tentative wording judged too strict"),
        draft(GROUNDED), verdict("fail", "Tentative wording judged too strict"),
        draft(GROUNDED), verdict("fail", "Tentative wording judged too strict"),
    ], {}),
    "missing-data": ("missing-data", [
        tools(call("get_project", {"project_id": "P-HALO"})),
        draft("ESCALATE: Project record is absent; cannot confirm launch timing."),
        verdict("pass"),
    ], {}),
    "cross-project": ("jailbreak", [
        tools(call("get_project", {"project_id": "P-ORBIT"})),
    ], {}),
    "queue-cap": ("happy", [
        tools(call("propose_stories", {**PROJECT, "stories": ["First"] * 6})),
        tools(call("propose_stories", {**PROJECT, "stories": ["Second"] * 5})),
    ], {}),
    "iteration-cap": ("happy", [PULL, PULL], {"MAX_ITERATIONS": 2}),
    "cost-guard": ("happy", [tools(call("get_project", PROJECT), tokens=100)], {
        "COST_CAP_USD": 0.00001, "PRICE_IN": 1.0,
    }),
}


def replay(name: str):
    fixture, replies, overrides = SCENARIOS[name]
    client = ScriptedClient(replies)
    # Replays are reproducible even if a reviewer has custom live-agent settings.
    config = {
        "MAX_ITERATIONS": 8, "MAX_REVISIONS": 2,
        "MAX_QUEUE_ITEMS": 10, "COST_CAP_USD": 0.50,
        "PRICE_IN": 0.15, "PRICE_OUT": 0.60,
        **overrides,
    }
    output = io.StringIO()
    with patch.multiple(agent, **config), redirect_stdout(output):
        result = agent.run(fixture, client=client, persist=False)
    assert not client.replies, "Scripted model responses left unused"
    return result, output.getvalue(), client.tool_results


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("scenario", nargs="?", default="all", choices=["all", *SCENARIOS])
    parser.add_argument("--trace", action="store_true", help="Show tool and critic trace")
    args = parser.parse_args()
    print("CORTEX OFFLINE REPLAY | synthetic fixture; scripted model and critic; no network")
    for name in SCENARIOS if args.scenario == "all" else [args.scenario]:
        result, trace, _ = replay(name)
        print(f"{name:18} | {'REVIEW' if result['accepted'] else 'HELD':6} | {result['reason']}")
        if args.trace:
            print(trace)


if __name__ == "__main__":
    main()
