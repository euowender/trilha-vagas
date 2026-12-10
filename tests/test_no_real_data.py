import os
import re
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(__file__), "..", "src"))

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))

# Real companies/people from the project author's own job search history.
# None of these may appear anywhere in the project: the demo is 100%
# simulated with fictitious companies and a generic profile.
BLOCKED = [
    "Deloitte", "WPP", "American Tower", "Odebrecht", "Simpress", "Gertec",
    "Samsung", "COOP", "SESI", "Foursys", "Apdata", "Webmotors", "Natura",
    "KPMG", "Maersk", "Datum", "Grant Thornton", "QI Tech", "PagBank",
    "Wtime", "São Judas", "Sao Judas", "Wender", "Gupy", "Catho", "InHire",
    "LinkedIn", "Empregare", "InfoJobs", "Indeed", "Vagas.com",
    "MJV", "T-Systems", "Preditiva", "SoftExpert", "TOTVS", "Serasa",
    "Stefanini", "Nava", "Trinks", "Kavak", "Creditas", "Pipefy",
    "Infosys", "NTT", "Keyrus", "Nelogica", "C6 Bank", "ITLean",
    "Nestlé", "Nestle", "Porto Seguro", "AlmapBBDO", "Agriness",
    "Indigo", "Randstad", "Suno", "Marjan", "Jobbol", "BairesDev",
    "Publicis", "ATECH", "Digisystem", "Allianz", "Webmotors",
]

TEXT_EXTS = {".py", ".md", ".json", ".txt", ".html", ".css", ".js"}


def _project_text_files():
    for dirpath, dirnames, filenames in os.walk(ROOT):
        dirnames[:] = [d for d in dirnames if d not in ("__pycache__", ".git")]
        for name in filenames:
            if os.path.splitext(name)[1] in TEXT_EXTS:
                yield os.path.join(dirpath, name)


class TestNoRealData(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.contents = {}
        for path in _project_text_files():
            if os.path.abspath(path) == os.path.abspath(__file__):
                continue  # this test file holds the blocklist itself
            with open(path, encoding="utf-8", errors="ignore") as fh:
                cls.contents[path] = fh.read()

    def test_no_real_company_names(self):
        offenders = []
        for path, text in self.contents.items():
            for term in BLOCKED:
                if re.search(r"(?<![A-Za-zÀ-ÿ])" + re.escape(term) + r"(?![A-Za-zÀ-ÿ])",
                             text, re.IGNORECASE):
                    offenders.append(f"{term} in {os.path.relpath(path, ROOT)}")
        self.assertEqual(offenders, [])

    def test_no_cpf_pattern(self):
        cpf = re.compile(r"\b\d{3}\.\d{3}\.\d{3}-\d{2}\b")
        for path, text in self.contents.items():
            self.assertIsNone(cpf.search(text), path)

    def test_no_email_pattern(self):
        email = re.compile(r"\b[\w.+-]+@[\w-]+\.[\w.]+\b")
        for path, text in self.contents.items():
            self.assertIsNone(email.search(text), path)

    def test_no_phone_pattern(self):
        phone = re.compile(r"\(\d{2}\)\s?9?\d{4}-\d{4}")
        for path, text in self.contents.items():
            self.assertIsNone(phone.search(text), path)

    def test_old_real_dataset_removed(self):
        self.assertFalse(os.path.exists(os.path.join(ROOT, "data", "applications.json")))
        self.assertFalse(os.path.exists(os.path.join(ROOT, "web", "data", "dashboard.json")))

    def test_simulated_declaration_present(self):
        readme = self.contents.get(os.path.join(ROOT, "README.md"), "")
        self.assertIn("simulated", readme.lower())


if __name__ == "__main__":
    unittest.main()
