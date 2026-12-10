import io
import json
import os
import sys
import tempfile
import unittest
from contextlib import redirect_stdout

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

from trilha_vagas.cli import build, main


class TestCli(unittest.TestCase):
    def test_build_exports(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = build(root=tmp)
            for rel in ("data/catalogo.json", "data/perfil.json",
                        "docs/metrics.json", "web/data/feed.json"):
                self.assertTrue(os.path.exists(os.path.join(tmp, rel)), rel)
            with open(os.path.join(tmp, "web/data/feed.json"), encoding="utf-8") as fh:
                feed = json.load(fh)
            self.assertTrue(feed["dados_simulados"])
            self.assertEqual(feed["contadores"]["analisadas"], 72)
            self.assertEqual(len(feed["feed"]), feed["contadores"]["recomendadas"])
            self.assertGreater(len(feed["candidaturas"]), 0)
            with open(os.path.join(tmp, "docs/metrics.json"), encoding="utf-8") as fh:
                metrics = json.load(fh)
            self.assertIn("simulados", metrics["dados"])

    def test_build_counters(self):
        with tempfile.TemporaryDirectory() as tmp:
            result = build(root=tmp)
            c = result["counters"]
            self.assertEqual(c["filtradas"] + c["recomendadas"], 72)

    def test_buscar_command(self):
        buf = io.StringIO()
        with redirect_stdout(buf):
            code = main(["buscar", "--limite", "3"])
        self.assertEqual(code, 0)
        out = buf.getvalue()
        self.assertIn("analisou 72 vagas simuladas", out)
        self.assertIn("/100]", out)

    def test_build_command(self):
        with tempfile.TemporaryDirectory() as tmp:
            os.environ["TRILHA_ROOT"] = tmp
            try:
                buf = io.StringIO()
                with redirect_stdout(buf):
                    code = main(["build"])
            finally:
                del os.environ["TRILHA_ROOT"]
            self.assertEqual(code, 0)
            self.assertIn("Catalogo simulado: 72 vagas", buf.getvalue())


if __name__ == "__main__":
    unittest.main()
