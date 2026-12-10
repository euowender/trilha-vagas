import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from trilha_vagas.catalog import PROFILE, generate_catalog

SCHEMA = {"id", "empresa", "titulo", "familia", "nivel", "contrato",
          "local", "modalidade", "salario_brl", "skills", "descricao",
          "publicada_dias_atras", "simulada"}


class TestCatalog(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.catalog = generate_catalog()

    def test_size_72(self):
        self.assertEqual(len(self.catalog), 72)

    def test_schema_complete(self):
        for p in self.catalog:
            self.assertEqual(set(p.keys()), SCHEMA)

    def test_all_simulated(self):
        self.assertTrue(all(p["simulada"] is True for p in self.catalog))

    def test_unique_ids(self):
        ids = [p["id"] for p in self.catalog]
        self.assertEqual(len(ids), len(set(ids)))

    def test_deterministic(self):
        self.assertEqual(generate_catalog(), self.catalog)

    def test_has_target_and_off_target_families(self):
        fams = {p["familia"] for p in self.catalog}
        self.assertTrue(set(PROFILE["familias_alvo"]) <= fams)
        self.assertIn("suporte", fams)
        self.assertIn("comercial", fams)

    def test_has_levels_above_target(self):
        niveis = {p["nivel"] for p in self.catalog}
        self.assertIn("pleno", niveis)
        self.assertIn("senior", niveis)

    def test_has_below_floor_salaries(self):
        abaixo = [p for p in self.catalog
                  if p["salario_brl"] is not None
                  and p["salario_brl"] < PROFILE["pretensao"][p["contrato"]]]
        self.assertGreater(len(abaixo), 0)

    def test_has_unannounced_salaries(self):
        self.assertTrue(any(p["salario_brl"] is None for p in self.catalog))

    def test_locations_varied(self):
        locais = {p["local"] for p in self.catalog}
        self.assertIn("Remoto", locais)
        self.assertIn("São Paulo/SP", locais)
        self.assertTrue(any(not l.startswith("São Paulo") and l != "Remoto"
                            for l in locais))

    def test_descriptions_mention_skills(self):
        for p in self.catalog:
            self.assertTrue(any(s in p["descricao"] for s in p["skills"]))

    def test_profile_is_generic(self):
        self.assertIn("simulado", PROFILE["nome"])
        self.assertEqual(PROFILE["pretensao"], {"estagio": 2500, "clt": 2500, "pj": 3500})


if __name__ == "__main__":
    unittest.main()
