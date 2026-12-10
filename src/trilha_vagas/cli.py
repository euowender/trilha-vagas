"""Command line interface and build pipeline.

Commands:
  python -m trilha_vagas build   Generate the simulated catalog, train the
                                 adherence model, export data/catalogo.json,
                                 data/perfil.json, docs/metrics.json and
                                 web/data/feed.json.
  python -m trilha_vagas buscar  Run the agent search and print the ranked
                                 feed with explanation factors.

All data is simulated: fictitious companies, postings and candidate profile.
"""

from __future__ import annotations

import argparse
import json
import os
import sys

from .agent import search, train_model
from .catalog import PROFILE, generate_catalog
from .features import FEATURE_NAMES
from .flow import initial_applications

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), "..", ".."))
SEED = 42


def build(root=ROOT):
    catalog = generate_catalog(seed=SEED)
    model, test_metrics = train_model(seed=SEED)
    feed, counters = search(model, catalog)
    applications = initial_applications(feed)

    metrics = {
        "seed": SEED,
        "features": FEATURE_NAMES,
        "dados": "100% simulados: empresas, vagas, perfil e desfechos fictícios "
                 "gerados com seed fixa. Nenhum dado real de candidato ou de "
                 "empresa é usado.",
        "treino": {
            "n_total": test_metrics["train_n"] + test_metrics["test_n"],
            "test": {k: v for k, v in test_metrics.items()
                     if k not in ("train_n", "test_n")},
            "caveat": "Labels are simulated process outcomes drawn from a "
                      "latent advancement probability plus 8% label noise. "
                      "Metrics describe the simulated benchmark, not real "
                      "hiring outcomes. The score is a prioritization aid.",
        },
        "catalogo": {"vagas": len(catalog), **counters},
        "model": model.to_dict(),
    }

    feed_export = {
        "gerado_por": "agente trilha-vagas (busca simulada sobre catálogo simulado)",
        "dados_simulados": True,
        "perfil": PROFILE,
        "contadores": counters,
        "feed": feed,
        "candidaturas": applications,
        "modelo": {
            "features": FEATURE_NAMES,
            "weights": model.weights,
            "bias": model.bias,
            "metricas_teste": metrics["treino"]["test"],
        },
    }

    def _write(relpath, payload):
        path = os.path.join(root, relpath)
        os.makedirs(os.path.dirname(path), exist_ok=True)
        with open(path, "w", encoding="utf-8") as fh:
            json.dump(payload, fh, ensure_ascii=False, indent=2)
        return path

    paths = [
        _write("data/catalogo.json", catalog),
        _write("data/perfil.json", PROFILE),
        _write("docs/metrics.json", metrics),
        _write("web/data/feed.json", feed_export),
    ]
    return {"catalog": catalog, "feed": feed, "counters": counters,
            "applications": applications, "metrics": metrics,
            "paths": paths, "model": model}


def main(argv=None):
    parser = argparse.ArgumentParser(prog="trilha_vagas")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("build", help="Generate catalog, train and export artifacts")
    p_buscar = sub.add_parser("buscar", help="Run the agent search and print the feed")
    p_buscar.add_argument("--limite", type=int, default=10)

    args = parser.parse_args(argv)

    if args.command == "build":
        result = build(root=os.environ.get("TRILHA_ROOT", ROOT))
        c = result["counters"]
        print(f"Catalogo simulado: {len(result['catalog'])} vagas")
        print(f"Agente: {c['analisadas']} analisadas, {c['filtradas']} filtradas, "
              f"{c['recomendadas']} recomendadas")
        print("Metricas de teste (simulado):", result["metrics"]["treino"]["test"])
        for path in result["paths"]:
            print("Wrote", path)
        return 0

    if args.command == "buscar":
        model, _ = train_model(seed=SEED)
        feed, counters = search(model)
        print(f"Agente analisou {counters['analisadas']} vagas simuladas; "
              f"{counters['filtradas']} fora dos filtros; "
              f"{counters['recomendadas']} recomendadas.\n")
        for p in feed[:args.limite]:
            salario = (f"R$ {p['salario_brl']:,.0f}" if p["salario_brl"] is not None
                       else "salário não anunciado")
            print(f"[{p['score']:>3}/100] {p['titulo']} — {p['empresa']} "
                  f"({p['local']}, {p['modalidade']}, {salario})")
            for f in p["fatores"]:
                print(f"        · {f['texto']}")
        return 0

    return 1


if __name__ == "__main__":
    sys.exit(main())
