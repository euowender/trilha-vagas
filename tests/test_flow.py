import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from trilha_vagas.agent import search, train_model
from trilha_vagas.flow import STATES, apply, can_transition, initial_applications, simulate_outcome


class TestFlow(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        model, _ = train_model()
        cls.feed, _ = search(model)

    def test_valid_transitions(self):
        self.assertTrue(can_transition("nova", "preparando"))
        self.assertTrue(can_transition("preparando", "enviada"))
        self.assertTrue(can_transition("enviada", "em_triagem"))
        self.assertTrue(can_transition("em_triagem", "teste"))

    def test_invalid_transitions(self):
        self.assertFalse(can_transition("nova", "entrevista"))
        self.assertFalse(can_transition("recusada", "teste"))
        self.assertFalse(can_transition("enviada", "nova"))

    def test_outcome_path_is_valid(self):
        for p in self.feed[:10]:
            path = simulate_outcome(p)
            prev = "nova"
            for state in path:
                self.assertTrue(can_transition(prev, state), f"{prev}->{state}")
                prev = state

    def test_outcome_deterministic(self):
        p = self.feed[0]
        self.assertEqual(simulate_outcome(p), simulate_outcome(p))

    def test_outcome_states_known(self):
        for p in self.feed:
            for state in simulate_outcome(p):
                self.assertIn(state, STATES)

    def test_apply_registers_application(self):
        app = apply(self.feed[0])
        self.assertEqual(app["vaga_id"], self.feed[0]["id"])
        self.assertIn(app["estado"], STATES)
        self.assertTrue(app["simulada"])
        self.assertGreater(len(app["historico"]), 0)

    def test_apply_without_simulation_stops_at_preparing(self):
        app = apply(self.feed[0], simulate=False)
        self.assertEqual(app["estado"], "preparando")

    def test_initial_applications(self):
        apps = initial_applications(self.feed, n=6)
        self.assertEqual(len(apps), 6)
        ids = {a["vaga_id"] for a in apps}
        self.assertEqual(len(ids), 6)

    def test_test_state_waits_for_candidate(self):
        found = [p for p in self.feed if simulate_outcome(p)[-1] == "teste"]
        if found:
            app = apply(found[0])
            self.assertIn("sua vez", app["estado_rotulo"])


if __name__ == "__main__":
    unittest.main()
