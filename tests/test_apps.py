"""End to end: compiles the example apps with Blood and drives them through the command line."""

import json
import os
import threading
import unittest

from support import ROOT, CliTest, build


def walk(nodes):
    for node in nodes:
        yield node
        yield from walk(node.get("children", []))


class Counter(CliTest):
    @classmethod
    def setUpClass(cls):
        cls.app = build("counter.main")

    def test_session_journey(self):
        self.ok("launch", self.app)
        self.ok("expect", "--text", "Clicked 0 times")
        self.ok("click", "--role", "button", "--name", "Add one")
        self.ok("expect", "--text", "Clicked 1 times")
        self.ok("click", "--role", "button", "--name", "Reset")
        self.ok("expect", "--text", "Clicked 0 times")
        self.ok("stop")
        self.assertIn("no_session", self.refused(3, "tree"))

    def test_tree_is_nested_and_readable(self):
        self.ok("launch", self.app)
        self.assertEqual(self.ok("tree"), (
            'group\n'
            '  text "Clicked 0 times"\n'
            '  group\n'
            '    button "Add one"\n'
            '    button "Reset"\n'))
        tree = json.loads(self.ok("tree", "--json"))["tree"]
        add = next(n for n in walk(tree) if n["name"] == "Add one")
        self.ok("click", "--id", add["id"])
        self.ok("click", "--path", "root/buttons/add")
        self.ok("expect", "--text", "Clicked 2 times")

    def test_ids_are_the_same_in_every_run(self):
        seen = []
        for _ in range(2):
            self.ok("launch", self.app)
            seen.append(self.ok("tree", "--json"))
            self.ok("stop")
        self.assertEqual(seen[0], seen[1])

    def test_failed_expect_shows_what_is_there(self):
        self.ok("launch", self.app)
        out = self.refused(1, "expect", "--text", "Clicked 5 times")
        self.assertIn('no node matches text="Clicked 5 times"', out)
        self.assertIn('text "Clicked 0 times"', out)

    def test_text_cannot_be_clicked(self):
        self.ok("launch", self.app)
        self.assertIn("not_actionable", self.refused(1, "click", "--role", "text"))

    def test_shipped_scenario(self):
        out = self.ok("run", self.app, os.path.join(ROOT, "examples/counter/scenario.json"))
        self.assertIn("passed: 8 of 8 steps", out)

    def test_two_sessions_do_not_share_state(self):
        self.ok("launch", self.app, "-s", "a")
        self.ok("launch", self.app, "-s", "b")
        self.addCleanup(self.cli, "stop", "-s", "a")
        self.addCleanup(self.cli, "stop", "-s", "b")
        self.ok("click", "-s", "a", "--name", "Add one")
        self.ok("expect", "-s", "a", "--text", "Clicked 1 times")
        self.ok("expect", "-s", "b", "--text", "Clicked 0 times")

    def test_concurrent_commands_are_all_applied(self):
        self.ok("launch", self.app)
        threads = [threading.Thread(target=self.cli, args=("click", "--name", "Add one")) for _ in range(8)]
        for t in threads:
            t.start()
        for t in threads:
            t.join()
        self.ok("expect", "--text", "Clicked 8 times")


class Checklist(CliTest):
    @classmethod
    def setUpClass(cls):
        cls.app = build("checklist.main")

    def test_ambiguous_click_is_refused_and_changes_nothing(self):
        self.ok("launch", self.app)
        before = self.ok("tree", "--json")
        out = self.refused(1, "click", "--role", "button", "--name", "Remove")
        self.assertIn('ambiguous: 3 nodes match role="button" name="Remove"', out)
        self.assertIn('[0] button "Remove" (near "Buy milk")', out)
        self.assertIn('[2] button "Remove" (near "Call the bank")', out)
        self.assertEqual(self.ok("tree", "--json"), before)

        self.ok("click", "--role", "button", "--name", "Remove", "--index", 1)
        self.ok("expect", "--name", "Water plants", "--absent")
        self.ok("expect", "--name", "Buy milk")
        self.assertIn("out of range", self.refused(1, "click", "--name", "Remove", "--index", 2))

    def test_no_match_lists_the_nearest(self):
        self.ok("launch", self.app)
        out = self.refused(1, "click", "--role", "button", "--name", "Remove all")
        self.assertIn("no_match", out)
        self.assertIn('button "Clear done"', out)
        self.assertNotIn("switch", out)

    def test_disabled_button(self):
        self.ok("launch", self.app)
        self.ok("expect", "--name", "Add", "--disabled")
        self.assertIn("disabled", self.refused(1, "click", "--name", "Add"))
        self.ok("type", "Pay rent", "--role", "text_field")
        self.ok("expect", "--name", "Add", "--no-disabled")

    def test_typing(self):
        self.ok("launch", self.app)
        field = ("--role", "text_field")
        self.ok("type", 'Order "crème" 日本', *field)
        self.ok("expect", *field, "--value", 'Order "crème" 日本', "--focused")
        self.ok("key", "backspace")
        self.ok("expect", *field, "--value", 'Order "crème" 日')
        self.ok("type", "Milk", "--clear")
        self.ok("expect", *field, "--value", "Milk")
        self.assertIn('value is "Milk", expected "Tea"', self.refused(1, "expect", *field, "--value", "Tea"))

    def test_time_only_moves_when_asked(self):
        self.ok("launch", self.app)
        self.ok("click", "--role", "switch", "--name", "Buy milk")
        self.ok("expect", "--name", "Buy milk", "--checked")
        self.ok("advance", 999)
        self.ok("expect", "--text", "Saving")
        self.ok("advance", 1)
        self.ok("expect", "--text", "Saved")

    def test_shipped_scenario(self):
        out = self.ok("run", self.app, os.path.join(ROOT, "examples/checklist/scenario.json"))
        self.assertIn("passed: 17 of 17 steps", out)

    def test_recording_replays(self):
        self.ok("launch", self.app, "--record", "session.json")
        self.ok("type", "Pay rent", "--role", "text_field")
        self.ok("tree")
        self.refused(1, "click", "--name", "Remove")  # Failed commands are not recorded.
        self.ok("click", "--role", "button", "--name", "Add")
        self.ok("expect", "--text", "1 of 4 done")
        self.ok("stop")
        with open(os.path.join(self.dir, "session.json"), encoding="utf-8") as f:
            doc = json.load(f)
        self.assertEqual(doc, {"stagehand": 1, "steps": [
            {"op": "type", "text": "Pay rent", "role": "text_field"},
            {"op": "click", "role": "button", "name": "Add"},
            {"op": "expect", "text": "1 of 4 done"},
        ]})
        self.assertIn("passed: 3 of 3 steps", self.ok("run", self.app, "session.json"))
        self.assertIn("already exists", self.refused(2, "launch", self.app, "--record", "session.json"))

    def test_run_stops_at_the_first_failure(self):
        path = self.scenario({"op": "expect", "text": "1 of 3 done"},
                             {"op": "click", "role": "button", "name": "Remove"},
                             {"op": "expect", "text": "never reached"})
        out = self.refused(1, "run", self.app, path)
        self.assertIn('FAIL   2  click role="button" name="Remove"', out)
        self.assertIn("(near \"Water plants\")", out)
        self.assertIn("failed: 1 of 3 steps", out)

        report = json.loads(self.refused(1, "run", self.app, path, "--json"))
        self.assertEqual((report["ok"], report["passed"], report["total"]), (False, 1, 3))
        self.assertEqual(report["error"]["code"], "ambiguous")
        self.assertEqual(len(report["error"]["candidates"]), 3)
        self.assertEqual([s["ok"] for s in report["steps"]], [True, False])

    def test_misspelt_step_is_a_usage_error(self):
        path = self.scenario({"op": "click", "role": "button", "nmae": "Quit"})
        self.assertIn("nmae", self.refused(2, "run", self.app, path))

    def test_actions_after_quit_are_refused(self):
        self.ok("launch", self.app)
        self.assertIn("the app has quit", self.ok("click", "--name", "Quit"))
        self.ok("expect", "--quit")
        self.assertIn("app_quit", self.refused(1, "click", "--name", "Clear done"))
        self.ok("stop")


if __name__ == "__main__":
    unittest.main()
