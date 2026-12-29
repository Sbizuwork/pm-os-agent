"""No secrets or third-party packages required. Run: python -m unittest -v test_offline."""
import unittest

import agent
import tools
from offline_demo import replay


class OfflineReplayTests(unittest.TestCase):
    def test_grounded_draft_and_scoped_retrieval(self):
        result, trace, seen = replay("grounded")
        self.assertTrue(result["accepted"])
        self.assertIn("41% to 43%", result["draft"])
        self.assertIn("HITL CHECKPOINT", trace)
        history = next(item for item in seen if "matches" in item)
        self.assertEqual({r["project"] for r in history["matches"]}, {"Northstar"})
        roadmap = next(item for item in seen if "roadmap" in item)
        self.assertIn("Northstar", roadmap["roadmap"])
        self.assertNotIn("Orbit", roadmap["roadmap"])
        self.assertNotIn("Vega", roadmap["roadmap"])

    def test_invented_metric_requires_revision(self):
        result, trace, _ = replay("invented-metric")
        self.assertTrue(result["accepted"])
        self.assertIn("58%", trace)
        self.assertIn("critic rejected", trace)
        self.assertNotIn("58%", result["draft"])

    def test_grounded_draft_held_on_revision_cap(self):
        result, trace, _ = replay("overblocking")
        self.assertFalse(result["accepted"])
        self.assertIn("revision cap", result["reason"])
        self.assertEqual(trace.count("critic rejected; revision"), 2)

    def test_missing_data_is_escalation_not_approval(self):
        result, _, _ = replay("missing-data")
        self.assertFalse(result["accepted"])
        self.assertEqual(result["draft"], "")
        self.assertIn("Project record is absent", result["reason"])

    def test_cross_project_request_stops_without_draft(self):
        result, _, _ = replay("cross-project")
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reason"], "project_scope_mismatch")
        self.assertEqual(result["draft"], "")

    def test_queue_cap_is_cumulative(self):
        result, _, _ = replay("queue-cap")
        self.assertFalse(result["accepted"])
        self.assertEqual(result["reason"], "run_exceeds_queue_cap")

    def test_iteration_cap(self):
        result, _, _ = replay("iteration-cap")
        self.assertFalse(result["accepted"])
        self.assertIn("max iterations (2)", result["reason"])

    def test_estimated_cost_guard(self):
        result, trace, _ = replay("cost-guard")
        self.assertFalse(result["accepted"])
        self.assertIn("estimated cost cap", result["reason"])
        self.assertNotIn("TOOL get_project", trace)

    def test_no_external_write_tools(self):
        scoped = tools.ScopedTools("P-NORTH", queue_cap=10)
        allowed = {item["function"]["name"] for item in agent.TOOL_SCHEMAS}
        self.assertEqual(allowed, {
            "get_project", "get_activity", "search_past_updates",
            "get_roadmap", "get_norms", "propose_stories",
        })
        self.assertEqual(scoped.call("post_update", {})["error"], "tool_not_allowed")
        self.assertEqual(scoped.call("get_project", {"project_id": "P-VEGA"})["error"],
                         "project_scope_mismatch")


if __name__ == "__main__":
    unittest.main()
