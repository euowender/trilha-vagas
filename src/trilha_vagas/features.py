"""Feature extraction for the adherence score (simulated catalog postings).

Features describe how well a posting matches the simulated candidate
profile: skill overlap, target level, location/modality, salary versus the
profile's floors, role-family fit, and negative signals. All features are
in [0, 1].
"""

from __future__ import annotations

from .catalog import PROFILE

FEATURE_NAMES = [
    "skill_match",
    "level_target",
    "location_ok",
    "salary_ok",
    "family_fit",
    "negative_signals",
    "has_salary_info",
    "data_or_ai_focus",
]


def extract_features(posting, profile=PROFILE):
    """Return (feature_vector, explanation_factors) for a catalog posting."""
    factors = []

    skills = set(posting["skills"])
    matched = sorted(skills & set(profile["skills"]))
    # Coverage of a strong posting's skill set (6 skills = full match),
    # penalized by skills the profile does not have.
    coverage = min(1.0, len(matched) / 6.0)
    purity = len(matched) / max(1, len(skills))
    skill_match = round(0.6 * coverage + 0.4 * purity, 4)
    if matched:
        factors.append((f"Skills que casam com o perfil: {', '.join(matched)}",
                        round(skill_match, 2)))

    level = 1.0 if posting["nivel"] in profile["niveis_alvo"] else 0.0
    if level:
        factors.append((f"Nível alvo ({posting['nivel']})", 1.0))

    location_ok = 1.0 if (posting["modalidade"] == "remoto"
                          or posting["local"].startswith("São Paulo")) else 0.0
    if location_ok:
        factors.append((f"Local compatível: {posting['local']} ({posting['modalidade']})", 1.0))

    salario = posting["salario_brl"]
    has_salary = 1.0 if salario is not None else 0.0
    if salario is not None:
        piso = profile["pretensao"][posting["contrato"]]
        # Continuous headroom: at the floor it is 0.5, at twice the floor
        # it saturates at 1.0; below the floor it drops proportionally.
        salary_ok = round(min(1.0, salario / (piso * 2.0)), 4)
        sinal = "acima do piso" if salario >= piso else "ABAIXO do piso"
        factors.append((f"Salário R$ {salario:,.0f} ({posting['contrato'].upper()}) — {sinal} de R$ {piso:,.0f}",
                        salary_ok))
    else:
        salary_ok = 0.5  # salário não anunciado: neutro, não é rejeição
        factors.append(("Salário não anunciado (neutro)", 0.5))

    family_fit = 1.0 if posting["familia"] in profile["familias_alvo"] else 0.0
    if family_fit:
        factors.append((f"Família alvo: {posting['familia']}", 1.0))

    negative = 0.0
    if posting["familia"] in ("suporte", "comercial"):
        negative += 0.5
        factors.append((f"Família fora do alvo: {posting['familia']}", -0.5))
    if posting["nivel"] in ("pleno", "senior"):
        negative += 0.5
        factors.append((f"Nível acima do alvo: {posting['nivel']}", -0.5))
    negative = min(1.0, negative)

    data_ai = 1.0 if posting["familia"] in ("ia", "dados") else 0.0

    vector = [round(skill_match, 4), level, location_ok, salary_ok,
              family_fit, negative, has_salary, data_ai]
    return vector, factors
