import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from trilha_vagas.agent import passes_filters, search, train_model
from trilha_vagas.catalog import PROFILE, generate_catalog
from trilha_vagas.features import FEATURE_NAMES, extract_features


def _posting(**kw):
    base = {
        "id": "vaga-999", "empresa": "Empresa Fictícia",
        "titulo": "Desenvolvedor(a) Júnior", "familia": "desenvolvimento",
        "nivel": "junior", "contrato": "clt", "local": "São Paulo/SP",
        "modalidade": "hibrido", "salario_brl": 4000,
        "skills": ["python", "react", "sql"], "descricao": "python react sql",
        "publicada_dias_atras": 1, "simulada": True,
    }
    base.update(kw)
    return base


class TestFeatures(unittest.TestCase):
    def test_vector_length_and_range(self):
        vec, _ = extract_features(_posting())
        self.assertEqual(len(vec), len(FEATURE_NAMES))
        self.assertTrue(all(0.0 <= v <= 1.0 for v in vec))

    def test_skill_match_full(self):
        vec, factors = extract_features(_posting())
        self.assertGreater(vec[0], 0.5)
        self.assertTrue(any("python" in t for t, _ in factors))

    def test_below_floor_salary_flagged(self):
        vec, factors = extract_features(_posting(salario_brl=1500))
        self.assertLess(vec[3], 0.5)
        self.assertTrue(any("ABAIXO" in t for t, _ in factors))

    def test_unannounced_salary_neutral(self):
        vec, _ = extract_features(_posting(salario_brl=None))
        self.assertEqual(vec[3], 0.5)
        self.assertEqual(vec[6], 0.0)

    def test_negative_signals(self):
        vec, _ = extract_features(_posting(familia="suporte", nivel="pleno"))
        self.assertEqual(vec[5], 1.0)

    def test_data_ai_focus(self):
        vec, _ = extract_features(_posting(familia="dados"))
        self.assertEqual(vec[7], 1.0)


class TestFilters(unittest.TestCase):
    def test_target_posting_passes(self):
        ok, reasons = passes_filters(_posting())
        self.assertTrue(ok)
        self.assertEqual(reasons, [])

    def test_support_filtered(self):
        ok, _ = passes_filters(_posting(familia="suporte"))
        self.assertFalse(ok)

    def test_pleno_filtered(self):
        ok, _ = passes_filters(_posting(nivel="pleno"))
        self.assertFalse(ok)

    def test_other_city_presencial_filtered(self):
        ok, _ = passes_filters(_posting(local="Rio de Janeiro/RJ",
                                         modalidade="presencial"))
        self.assertFalse(ok)

    def test_remote_anywhere_passes(self):
        ok, _ = passes_filters(_posting(local="Remoto", modalidade="remoto"))
        self.assertTrue(ok)

    def test_below_floor_filtered(self):
        ok, _ = passes_filters(_posting(salario_brl=2000))
        self.assertFalse(ok)

    def test_unannounced_salary_not_filtered(self):
        ok, _ = passes_filters(_posting(salario_brl=None))
        self.assertTrue(ok)


class TestSearch(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.model, cls.metrics = train_model()
        cls.feed, cls.counters = search(cls.model)

    def test_counters_consistent(self):
        c = self.counters
        self.assertEqual(c["analisadas"], 72)
        self.assertEqual(c["filtradas"] + c["recomendadas"], 72)
        self.assertEqual(c["recomendadas"], len(self.feed))

    def test_feed_sorted_by_score_desc(self):
        scores = [p["score"] for p in self.feed]
        self.assertEqual(scores, sorted(scores, reverse=True))

    def test_feed_only_target_postings(self):
        for p in self.feed:
            ok, _ = passes_filters(p)
            self.assertTrue(ok, p["id"])

    def test_scores_in_range(self):
        self.assertTrue(all(0 <= p["score"] <= 100 for p in self.feed))

    def test_every_posting_has_factors(self):
        for p in self.feed:
            self.assertGreater(len(p["fatores"]), 0)

    def test_search_deterministic(self):
        feed2, counters2 = search(self.model)
        self.assertEqual([p["id"] for p in feed2], [p["id"] for p in self.feed])
        self.assertEqual(counters2, self.counters)

    def test_limit(self):
        feed, _ = search(self.model, limit=5)
        self.assertEqual(len(feed), 5)

    def test_top_scores_beat_bottom(self):
        self.assertGreater(self.feed[0]["score"], self.feed[-1]["score"])


if __name__ == "__main__":
    unittest.main()
