"""Application flow: state machine with deterministic simulated outcomes.

States: nova -> preparando -> enviada -> em_triagem -> teste | entrevista |
recusada | aguardando. Outcomes are simulated deterministically from the
adherence score and a seeded hash of the posting id, so the demo behaves
the same on every run. Technical tests are never answered by the agent:
the state stops at "teste" and waits for the candidate.
"""

from __future__ import annotations

import hashlib
import random

STATES = ["nova", "preparando", "enviada", "em_triagem",
          "teste", "entrevista", "recusada", "aguardando"]

_TRANSITIONS = {
    "nova": ["preparando"],
    "preparando": ["enviada"],
    "enviada": ["em_triagem"],
    "em_triagem": ["teste", "entrevista", "recusada", "aguardando"],
    "teste": ["entrevista", "recusada", "aguardando"],
    "entrevista": ["recusada", "aguardando"],
    "recusada": [],
    "aguardando": ["teste", "entrevista", "recusada"],
}

_ROTULOS = {
    "nova": "Nova",
    "preparando": "Agente preparando candidatura",
    "enviada": "Candidatura enviada",
    "em_triagem": "Em triagem",
    "teste": "Teste técnico liberado — sua vez",
    "entrevista": "Entrevista agendada",
    "recusada": "Processo encerrado",
    "aguardando": "Aguardando retorno",
}


def can_transition(origem, destino):
    return destino in _TRANSITIONS.get(origem, [])


def _rng_for(posting_id, seed=7):
    digest = hashlib.sha256(f"{seed}:{posting_id}".encode()).hexdigest()
    return random.Random(int(digest[:12], 16))


def simulate_outcome(posting):
    """Deterministic simulated outcome path for one application."""
    rng = _rng_for(posting["id"])
    score = posting.get("score", 50) / 100.0
    path = ["preparando", "enviada", "em_triagem"]
    r = rng.random()
    if r < score * 0.55:
        path.append("teste" if rng.random() < 0.6 else "entrevista")
    elif r < score * 0.55 + 0.25:
        path.append("aguardando")
    else:
        path.append("recusada")
    return path


def apply(posting, simulate=True):
    """Register an application to a posting (agent prepares and sends it)."""
    path = simulate_outcome(posting) if simulate else ["preparando"]
    estado = path[-1]
    return {
        "vaga_id": posting["id"],
        "empresa": posting["empresa"],
        "titulo": posting["titulo"],
        "score": posting.get("score"),
        "estado": estado,
        "estado_rotulo": _ROTULOS[estado],
        "historico": [{"estado": s, "rotulo": _ROTULOS[s]} for s in path],
        "simulada": True,
    }


def initial_applications(feed, n=6):
    """Seed the demo with a few applications already in flight."""
    return [apply(p) for p in feed[:n]]
