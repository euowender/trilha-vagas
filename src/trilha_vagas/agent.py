"""The trilha-vagas agent: search, filter, score and rank postings.

In this demo the "search" runs over the simulated catalog (declared as
simulated everywhere). The agent applies the candidate's hard filters,
scores adherence with the trained model, and returns a ranked feed where
every posting carries its explanation factors ("why this job").
"""

from __future__ import annotations

from .catalog import PROFILE, generate_catalog, generate_training_set
from .features import FEATURE_NAMES, extract_features
from .model import LogisticRegression, evaluate, train_test_split


def train_model(seed=42):
    """Train the adherence model on the simulated labeled set."""
    postings, y = generate_training_set(seed=seed + 1)
    X = [extract_features(p)[0] for p in postings]
    X_train, y_train, X_test, y_test = train_test_split(X, y, seed=seed)
    model = LogisticRegression(len(FEATURE_NAMES)).fit(X_train, y_train)
    metrics = evaluate(model, X_test, y_test)
    metrics["train_n"] = len(X_train)
    metrics["test_n"] = len(X_test)
    return model, metrics


def passes_filters(posting, profile=PROFILE):
    """Hard filters from the candidate profile. Returns (ok, reasons)."""
    reasons = []
    if posting["familia"] not in profile["familias_alvo"]:
        reasons.append(f"família fora do alvo ({posting['familia']})")
    if posting["nivel"] not in profile["niveis_alvo"]:
        reasons.append(f"nível fora do alvo ({posting['nivel']})")
    if not (posting["modalidade"] == "remoto"
            or posting["local"].startswith("São Paulo")):
        reasons.append(f"local fora do alvo ({posting['local']})")
    salario = posting["salario_brl"]
    if salario is not None and salario < profile["pretensao"][posting["contrato"]]:
        reasons.append("salário anunciado abaixo do piso")
    return (not reasons), reasons


def search(model, catalog=None, profile=PROFILE, limit=None):
    """Run the agent search: filter, score, rank. Returns (feed, counters)."""
    catalog = catalog if catalog is not None else generate_catalog()
    feed = []
    filtered = 0
    for posting in catalog:
        ok, _reasons = passes_filters(posting, profile)
        if not ok:
            filtered += 1
            continue
        vector, factors = extract_features(posting, profile)
        score = round(model.predict_proba(vector) * 100)
        feed.append({
            **posting,
            "score": score,
            "fatores": [{"texto": t, "peso": w} for t, w in factors],
        })
    feed.sort(key=lambda p: (-p["score"], p["publicada_dias_atras"], p["id"]))
    counters = {
        "analisadas": len(catalog),
        "filtradas": filtered,
        "recomendadas": len(feed),
    }
    if limit:
        feed = feed[:limit]
    return feed, counters
