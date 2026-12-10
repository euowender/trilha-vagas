# trilha-vagas

A job-application **agent** for tech candidates: it searches postings,
filters them against the candidate's profile, scores adherence with a
machine-learning model, brings the best matches to the main screen ranked,
and prepares the application when the candidate clicks "apply".

**All data in this demo is simulated** — fictitious companies, fictitious
postings, a generic simulated candidate profile, and simulated process
outcomes, all generated deterministically from a fixed seed. No real
candidate data and no real company data is used anywhere.

## Problem

Job seekers burn hours every day scanning portals, filtering out postings
that never fit (wrong level, wrong city, salary below their floor), and
retyping the same data into dozens of forms. Mass-apply tools ignore fit;
spreadsheets ignore signals. trilha-vagas flips the flow: the agent does
the searching and ranking, and the candidate only decides.

## How the agent works

1. **Search** (`src/trilha_vagas/agent.py`) — the agent scans the posting
   catalog (in this demo, a simulated catalog of 72 tech postings; see
   "Real-portal architecture" below for the production path).
2. **Filter** — hard filters from the profile: target role families
   (development, AI, data, systems, QA, DevOps), target levels (intern /
   junior), São Paulo or remote, and advertised salary at or above the
   profile's floors (intern/CLT R$ 2,500; PJ R$ 3,500). Postings that fail
   never reach the screen.
3. **Score** — a logistic regression implemented from scratch
   (`model.py`, batch gradient descent, L2 regularization, deterministic)
   estimates adherence from eight features (`features.py`): skill overlap,
   target level, location fit, salary versus floors, role-family fit,
   negative signals, salary presence, and data/AI focus.
4. **Explain** — every recommended posting carries its factors ("why this
   job"): which profile skills match, location, salary versus floor, and
   any negative signals.
5. **Apply** (`flow.py`) — clicking "apply" runs a state machine
   (`nova → preparando → enviada → em_triagem → teste / entrevista /
   recusada / aguardando`). Outcomes are simulated deterministically from
   the adherence score. Technical tests are never answered by the agent:
   the flow stops at `teste` and waits for the candidate.

## Simulated data (declared)

- `data/catalogo.json` — 72 simulated tech postings from fictitious
  companies (e.g., "NuvemPay", "DataForge"), spanning target families
  (development, AI, data, systems, QA, DevOps) and off-target ones
  (support, commercial, mid/senior) so the filters have real work to do.
  Locations mix São Paulo, remote and other cities; salaries include
  below-floor and unannounced cases.
- `data/perfil.json` — a generic simulated junior tech candidate profile.
  Salary floors are generic market values, not tied to any real person.
- Training labels are simulated process outcomes drawn from a latent
  advancement probability plus 5% label noise (`catalog.py`).
- A test suite (`tests/test_no_real_data.py`) enforces the boundary: it
  scans every project text file against a blocklist of real company and
  portal names and fails on CPF/e-mail/phone patterns.

## Metrics (simulated benchmark)

Metrics live in `docs/metrics.json` and describe the simulated benchmark
only — they are not real hiring outcomes. The adherence score is a
prioritization aid: it ranks postings so the candidate applies first where
fit is strongest.

## Real-portal architecture (future integration)

The demo's catalog is a stand-in for portal connectors. A production
version would keep the same agent loop and swap the catalog source:

- **Connectors** per portal (official APIs where available, structured
  feeds otherwise) normalize postings into the catalog schema.
- **Profile service** stores the candidate's filters, floors and answer
  bank; the agent reads them at search time.
- **Application runner** fills forms from the answer bank and pauses for
  candidate approval before any submit; scored/technical tests are always
  handed back to the candidate.
- **Outcome tracker** records real process states (replies, tests,
  interviews) so the model can later be retrained on real advancement
  labels instead of simulated ones.

## Run it

```bash
PYTHONPATH=src python -m trilha_vagas build    # catalog, model, exports
PYTHONPATH=src python -m trilha_vagas buscar   # ranked feed with factors
PYTHONPATH=src python -m unittest discover -s tests -v
```

Exports: `web/data/feed.json` (profile, agent counters, ranked feed with
scores and factors, seeded applications) for the web front-end, and
`docs/metrics.json` for the simulated benchmark.

## Stack

Python 3 standard library only. Logistic regression, feature extraction,
state machine and catalog generation are implemented from scratch; tests
use `unittest`.
