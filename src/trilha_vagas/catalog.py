"""Simulated job catalog for the trilha-vagas agent demo.

Everything here is invented: fictitious companies, fictitious postings and a
fictitious candidate profile. The catalog exists so the agent can run its
search/scoring/application loop end to end without touching real portals or
real personal data. Generation is deterministic (fixed seed).
"""

from __future__ import annotations

import random

SEED = 42

PROFILE = {
    "nome": "Candidata(o) Tech — perfil simulado",
    "resumo": "Desenvolvedor(a) júnior em início de carreira, foco em "
              "desenvolvimento de sistemas, IA aplicada e dados.",
    "skills": ["python", "java", "react", "javascript", "sql",
               "inteligencia artificial", "machine learning", "dados",
               "power bi", "excel", "git", "apis rest", "testes automatizados"],
    "cidade": "São Paulo/SP",
    "modalidades": ["remoto", "hibrido", "presencial"],
    "pretensao": {"estagio": 2500, "clt": 2500, "pj": 3500},
    "familias_alvo": ["desenvolvimento", "ia", "dados", "sistemas", "qa", "devops"],
    "niveis_alvo": ["estagio", "junior"],
}

EMPRESAS = [
    "NuvemPay", "DataForge", "Orbita Labs", "Vetor Digital", "Prisma Tech",
    "Kubo Sistemas", "Alvorada Soft", "Nexo Cloud", "Faro Analytics",
    "Tijolo Digital", "Sinal Verde Tech", "Mapa Vivo", "Cacto Software",
    "Brisa Mobile", "Farol Dados", "EcoLog Tech", "Ponte Digital",
    "Turbo Frete Tech", "Lume Health", "Casa Codigo Labs", "Viva Agro Tech",
    "Onda Bank Digital", "Sopro Seguros Tech", "Rota Livre Sistemas",
]

# (familia, nivel, titulo, skills_tipicas, contrato_tipico)
_TEMPLATES = [
    ("desenvolvimento", "junior", "Desenvolvedor(a) Full Stack Júnior",
     ["python", "react", "javascript", "sql", "apis rest", "git"], "clt"),
    ("desenvolvimento", "junior", "Desenvolvedor(a) Back-end Júnior",
     ["java", "sql", "apis rest", "git"], "clt"),
    ("desenvolvimento", "junior", "Desenvolvedor(a) Front-end Júnior",
     ["react", "javascript", "git"], "pj"),
    ("desenvolvimento", "estagio", "Estágio em Desenvolvimento de Sistemas",
     ["python", "javascript", "sql", "git"], "estagio"),
    ("desenvolvimento", "estagio", "Estágio em Desenvolvimento Web",
     ["react", "javascript", "git"], "estagio"),
    ("ia", "junior", "Analista de IA Júnior",
     ["python", "machine learning", "dados", "sql"], "clt"),
    ("ia", "estagio", "Estágio em Inteligência Artificial",
     ["python", "machine learning", "dados"], "estagio"),
    ("ia", "junior", "Desenvolvedor(a) de Agentes de IA Júnior",
     ["python", "apis rest", "inteligencia artificial", "git"], "pj"),
    ("dados", "junior", "Analista de Dados Júnior",
     ["sql", "python", "power bi", "excel", "dados"], "clt"),
    ("dados", "junior", "Analista de BI Júnior",
     ["sql", "power bi", "excel", "dados"], "clt"),
    ("dados", "estagio", "Estágio em Dados e BI",
     ["sql", "excel", "power bi", "dados"], "estagio"),
    ("sistemas", "junior", "Analista de Sistemas Júnior",
     ["sql", "java", "excel", "git"], "clt"),
    ("sistemas", "junior", "Analista de Implantação de Sistemas Júnior",
     ["sql", "excel", "apis rest"], "clt"),
    ("qa", "junior", "Analista de QA Júnior",
     ["testes automatizados", "python", "git", "sql"], "clt"),
    ("qa", "estagio", "Estágio em Qualidade de Software",
     ["testes automatizados", "javascript", "git"], "estagio"),
    ("devops", "junior", "Analista DevOps Júnior",
     ["python", "git", "sql", "apis rest"], "pj"),
    # Fora do alvo (para o filtro trabalhar):
    ("suporte", "junior", "Analista de Suporte Técnico Júnior",
     ["excel", "sql"], "clt"),
    ("suporte", "junior", "Analista de Help Desk Júnior",
     ["excel"], "clt"),
    ("desenvolvimento", "pleno", "Desenvolvedor(a) Full Stack Pleno",
     ["python", "react", "sql", "apis rest"], "clt"),
    ("dados", "senior", "Cientista de Dados Sênior",
     ["python", "machine learning", "sql", "dados"], "clt"),
    ("comercial", "junior", "Executivo(a) de Vendas Tech Júnior",
     ["excel"], "clt"),
    ("desenvolvimento", "junior", "Desenvolvedor(a) Mobile Júnior",
     ["javascript", "react", "git"], "clt"),
]

_LOCAIS = [
    ("São Paulo/SP", "presencial"),
    ("São Paulo/SP", "hibrido"),
    ("Remoto", "remoto"),
    ("Remoto", "remoto"),
    ("Campinas/SP", "hibrido"),
    ("Rio de Janeiro/RJ", "presencial"),
    ("Belo Horizonte/MG", "presencial"),
]

_FAIXAS = {  # (min, max) por contrato; alguns valores caem abaixo do piso
    "estagio": (1200, 3200),
    "clt": (1800, 5500),
    "pj": (2500, 7000),
}

_DESCRICOES = [
    "Você vai atuar no time de produto, participando de rituais ágeis, "
    "revisões de código e entregas contínuas. Buscamos alguém com base em "
    "{skills} e vontade de aprender com mentoria.",
    "Posição para atuar com {skills} em projetos de clientes de médio porte. "
    "Valorizamos comunicação clara, organização e interesse por boas práticas "
    "de engenharia.",
    "Time enxuto e colaborativo. No dia a dia: desenvolver funcionalidades, "
    "corrigir bugs, escrever testes e documentar. Stack principal: {skills}.",
    "Oportunidade para crescer tecnicamente com acompanhamento de pessoas "
    "sêniores. Requisitos: conhecimento em {skills} e disponibilidade para "
    "trabalho em equipe.",
]


def _salario(rng, contrato):
    if rng.random() < 0.25:
        return None  # salário não anunciado
    lo, hi = _FAIXAS[contrato]
    return int(rng.randrange(lo, hi + 1, 100))


def generate_catalog(n=72, seed=SEED):
    """Return the simulated catalog: list of posting dicts (deterministic)."""
    rng = random.Random(seed)
    catalog = []
    for i in range(n):
        familia, nivel, titulo, skills, contrato = _TEMPLATES[i % len(_TEMPLATES)]
        skills = list(skills)
        # Some postings ask for skills outside the profile, so adherence
        # scores spread out instead of saturating.
        if i % 3 == 1:
            skills.append(["php", "kotlin", "ruby", "go", "swift", "c#"][i % 6])
        if i % 5 == 2 and len(skills) > 3:
            skills = skills[:-1]
        empresa = EMPRESAS[(i * 7 + 3) % len(EMPRESAS)]
        local, modalidade = _LOCAIS[rng.randrange(len(_LOCAIS))]
        salario = _salario(rng, contrato)
        skills_txt = ", ".join(skills)
        descricao = _DESCRICOES[rng.randrange(len(_DESCRICOES))].format(skills=skills_txt)
        catalog.append({
            "id": f"vaga-{i + 1:03d}",
            "empresa": empresa,
            "titulo": titulo,
            "familia": familia,
            "nivel": nivel,
            "contrato": contrato,
            "local": local,
            "modalidade": modalidade,
            "salario_brl": salario,
            "skills": skills,
            "descricao": descricao,
            "publicada_dias_atras": rng.randrange(0, 30),
            "simulada": True,
        })
    return catalog


def latent_advance_probability(posting, profile=PROFILE):
    """Ground-truth (simulated) probability that a process advances.

    Used only to label the simulated training set; the model must learn the
    pattern from features, not from this function.
    """
    skills = set(posting["skills"])
    match = len(skills & set(profile["skills"])) / max(1, len(skills))
    p = 0.05 + 0.55 * match
    if posting["familia"] in profile["familias_alvo"]:
        p += 0.18
    if posting["nivel"] in profile["niveis_alvo"]:
        p += 0.15
    if posting["modalidade"] == "remoto" or posting["local"].startswith("São Paulo"):
        p += 0.10
    salario = posting["salario_brl"]
    if salario is not None:
        piso = profile["pretensao"][posting["contrato"]]
        p += 0.06 if salario >= piso else -0.10
    if posting["familia"] in ("suporte", "comercial"):
        p -= 0.20
    # Sharpen toward the extremes so the simulated pattern is learnable
    # while remaining stochastic.
    import math
    return 1.0 / (1.0 + math.exp(-(p - 0.50) * 9.0))


def generate_training_set(n=600, seed=SEED + 1):
    """Simulated labeled postings for training the adherence model.

    Labels are simulated process outcomes (advanced or not) drawn from the
    latent probability, with 5% label noise. Deterministic.
    """
    rng = random.Random(seed)
    base = generate_catalog(72, seed=SEED)
    skill_pool = sorted({s for t in _TEMPLATES for s in t[3]}
                        | {"php", "ruby", "go", "kotlin", "swift", "c#"})
    X, y = [], []
    for i in range(n):
        posting = dict(base[rng.randrange(len(base))])
        # Vary the skill set so feature vectors spread out instead of
        # repeating the 72 catalog templates verbatim.
        k = rng.randrange(2, 7)
        posting["skills"] = sorted(rng.sample(skill_pool, k))
        if rng.random() < 0.3:
            posting["salario_brl"] = _salario(rng, posting["contrato"])
        if rng.random() < 0.2:
            posting["local"], posting["modalidade"] = _LOCAIS[rng.randrange(len(_LOCAIS))]
        if rng.random() < 0.35:
            # Balance the simulated outcomes: a share of samples comes from
            # off-target families/levels, like a real portal feed would.
            fam, niv, titulo, _sk, contrato = _TEMPLATES[rng.randrange(len(_TEMPLATES))]
            posting["familia"], posting["nivel"] = fam, niv
            posting["titulo"], posting["contrato"] = titulo, contrato
        p = latent_advance_probability(posting)
        label = 1 if rng.random() < p else 0
        if rng.random() < 0.05:
            label = 1 - label
        X.append(posting)
        y.append(label)
    return X, y
