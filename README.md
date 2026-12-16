# AgentForge

[![CI](https://github.com/ege-arhan/Agent-Forge/actions/workflows/ci.yml/badge.svg)](https://github.com/ege-arhan/Agent-Forge/actions/workflows/ci.yml) [![Security](https://github.com/ege-arhan/Agent-Forge/actions/workflows/security.yml/badge.svg)](https://github.com/ege-arhan/Agent-Forge/actions/workflows/security.yml) [![Release](https://img.shields.io/github/v/release/ege-arhan/Agent-Forge)](https://github.com/ege-arhan/Agent-Forge/releases) [![Python](https://img.shields.io/badge/python-3.12%2B-blue)](https://github.com/ege-arhan/Agent-Forge/blob/main/pyproject.toml) [![License](https://img.shields.io/badge/license-Apache--2.0-green)](https://github.com/ege-arhan/Agent-Forge/blob/main/LICENSE)

**Your agent passed review, then quietly got worse. AgentForge versions every agent
config, runs each change in a sandbox against the same benchmark, and blocks the
regression before it ships — open source, self-hosted.**

[Five-minute offline tour](docs/tour.md) ·
[Quick start](#quick-start-offline-no-api-key) ·
[Documentation](docs/README.md) ·
[Architecture](ARCHITECTURE.md) ·
[Security](SECURITY.md) ·
[What is tested](#what-is-tested)

AgentForge treats an LLM agent the way CI/CD treats code: every agent
configuration (model, prompt, tools, memory, limits, sandbox) is a stored,
versioned artifact; every run is recorded and reproducible; every change is
evaluated against the same benchmark before it is trusted; and risky actions
wait for a human.

```
BUILD ─► RUN ─► EVALUATE ─► ANALYZE ─► IMPROVE ─► RE-RUN ─► REGRESSION CHECK ─► APPROVE / BLOCK
  │                                                                                  │
  └───────────────────────────── next agent version ◄────────────────────────────────┘
```

| Stage | What exists |
|---|---|
| BUILD | Declarative agent configs (YAML), stored as immutable versions |
| RUN | Instrumented runtime; sandboxed tools (per-run workspace, hardened Docker sandbox); every step, tool call, token count and error recorded; human approval before sensitive tool calls |
| EVALUATE | Deterministic evaluators (tests, file/output checks, tool usage, step budgets), optional LLM judge; benchmark suites with visible, hidden and process checks |
| ANALYZE | Each failed run classified from its record (step limit, tests failed, tool errors, provider or infrastructure errors, ...) with evidence |
| IMPROVE | Rule-based or manual proposals limited to an allowlist of config paths (never the approval policy, credentials or endpoints); applied as a new agent version |
| RE-RUN | The new version benchmarked on the baseline's exact suite snapshot |
| REGRESSION CHECK | Baseline-vs-candidate comparison (Wilson intervals, per-task changes, verdict) and the CI gate `agentforge bench gate`: exit 0 pass, 1 regression, 2 cannot decide |
| APPROVE / BLOCK | A failing gate blocks the pipeline; sensitive tool calls pause until an operator approves or denies them; GitHub changes are opened as **draft** PRs and never merged by AgentForge |

**Why it exists.** An agent is a model plus a prompt, tools, limits and an
environment; a change to any of them can make it better on one task and worse
on another. AgentForge makes those changes measurable and reviewable: which
version ran, in which sandbox, against which benchmark, why a run failed, what
was changed in response, and whether the change regressed anything.

**Not primarily another LLM wrapper.** It works with Anthropic, OpenAI, Gemini,
OpenRouter, OpenCode Go and local models, but its focus is what happens around
the model. Tracing platforms, evaluation harnesses and agent frameworks each
cover part of this; AgentForge keeps the whole loop in one self-hosted tool
(SQLite or PostgreSQL, Docker) with one data model, so a change can be traced
from the failure that motivated it to the benchmark and gate that confirmed or
rejected it.

> Status: 0.2.0, alpha. Core engine, API, CLI, dashboard, benchmarks,
> improvement loop, CI regression gate, human approval gate and GitHub
> workflow are implemented and tested. Validated with real models on a small
> scale (see [Real-model validation](#real-model-validation)). See
> [ROADMAP.md](ROADMAP.md) and [docs/STATUS.md](docs/STATUS.md).

![Dashboard overview](docs/screenshots/dashboard-light.png)

*The dashboard with OFFLINE demo data (scripted provider, no model calls).*

![Walk-through: an improvement cycle, then a run approved at the gate](docs/screenshots/tour.gif)

*A 23-second walk-through of the [offline tour](docs/tour.md)'s data: the
agent's improvement cycle with its gate verdict, then a run that waits at the
approval gate is approved and finishes. OFFLINE demo data; it shows the
dashboard, not model performance.*

## Features

- **Multi-provider**: Anthropic (Claude), OpenAI, OpenRouter, Gemini
  (native `generateContent` API), OpenCode Go (OpenAI-compatible endpoint, set
  `model.base_url`), local OpenAI-compatible servers (Ollama, vLLM,
  LM Studio), plus a deterministic *scripted* provider for offline tests.
- **Instrumented runtime**: ReAct or plan-and-execute loop with LLM retry
  policies, timeouts, cancellation, step and tool-call budgets, and
  evaluation-driven retries. Every run records steps, tool calls, errors,
  token usage, estimated cost (only when pricing is known) and evaluation.
- **Tools with guardrails**: filesystem, terminal, git, HTTP and GitHub tools
  behind a plugin registry; every call is schema-validated, permission-checked,
  time-limited, truncated and secret-redacted.
- **Sandboxes**: per-run workspaces; a hardened Docker sandbox (no network,
  read-only root, dropped capabilities, resource limits, non-root).
- **Memory**: context compaction for long runs, persistent per-agent memory
  with recall, and `remember`/`recall` tools.
- **Evaluation**: built-in evaluators (tests pass, file checks, output checks,
  step budgets, tool usage, LLM judge) and custom Python evaluators.
- **Benchmarks & experiments**: YAML suites with initial state, allowed tools
  and success criteria; repeated runs with confidence intervals; experiments
  that compare models, prompts, tools or strategies against a baseline.
- **Agent improvement loop**: agent version → benchmark → evaluation →
  failure analysis → improvement proposal → new version → benchmark again →
  comparison, with the full history kept (immutable agent versions, suite
  snapshots, analyses, proposals, verdicts). Proposals are rule-based by
  default; a model can be asked instead (optional, validated against a
  narrower allowlist, not yet tried with a real model). See
  [docs/improvement.md](docs/improvement.md).
- **Honest results**: offline (scripted) and real-model results are separate
  result classes that are never mixed; unmeasured values (tokens, cost) are
  `null`, never guessed.
- **Dogfooding**: six agents (coding, debugging, data analysis, security
  analysis, GitHub issue solving, and an engineering agent for the harder
  `dogfood-hard` suite and the repository-with-issues suite `dogfood-swe`)
  with reproducible tasks, hidden checks and offline reference solutions —
  see [dogfood/README.md](dogfood/README.md).
- **GitHub**: issue → repository analysis → implementation → tests →
  evaluation → branch → commit → **draft** PR. AgentForge never merges.
- **Observability**: structured JSON logs with secret redaction, live
  server-sent events, OpenTelemetry traces (GenAI conventions) and
  Prometheus metrics — see [docs/observability.md](docs/observability.md).
- **Interfaces**: CLI, REST API with live server-sent events, and a web
  dashboard with execution traces, evaluation results, benchmark history and
  experiment comparisons.

## Architecture

```mermaid
flowchart LR
    WEB[Dashboard] --> API
    CLI & API --> RT[Agent Runtime]
    RT --> LLM[LLM providers]
    RT --> EX[Tool executor] --> SB[Sandbox]
    RT --> MEM[Memory]
    RT --> EV[Evaluators]
    BE[Benchmarks / Experiments] --> RT
    GH[GitHub workflow] --> RT
    RT -- events --> DB[(SQLite / PostgreSQL)]
```

Details, design decisions and trust boundaries: [ARCHITECTURE.md](ARCHITECTURE.md).

## Installation

Requires Python 3.12+ and [uv](https://docs.astral.sh/uv/).

One command, no clone (installs the CLI into an isolated environment):

```bash
uvx --from git+https://github.com/ege-arhan/Agent-Forge agentforge --version
```

To keep it on your PATH instead: `uv tool install --from git+https://github.com/ege-arhan/Agent-Forge agentforge`.

Working on AgentForge itself? Clone it:

```bash
git clone https://github.com/ege-arhan/Agent-Forge && cd Agent-Forge
uv sync --all-extras            # or: pip install -e '.[all]'
source .venv/bin/activate
```

Extras: `anthropic`, `openai` (also used for OpenRouter and local servers),
`postgres`, `otel`, `all`. Gemini needs no extra.

With Docker Compose (API + PostgreSQL + dashboard):

```bash
cp .env.example .env            # add provider keys
docker compose up --build       # dashboard http://localhost:3000, API http://localhost:8000/docs
```

## Quick start (offline, no API key)

The scripted demo agent replays fixed solutions, so you can see the whole
pipeline without a model. Its scores say nothing about real models. The demo
reads `examples/` from the checkout, so run it inside a clone (the `uvx`
install ships the CLI only).

**Five-minute tour:** `uv run python scripts/tour.py` walks the whole loop —
benchmark → failure analysis → proposal → v2 → re-benchmark → comparison →
regression gate — offline, checking every exit code. The annotated transcript
is in [docs/tour.md](docs/tour.md).

```bash
agentforge bench run examples/benchmarks/starter.yaml -a examples/agents/scripted-demo.yaml
agentforge runs list
agentforge runs show <run-id>
```

With a real model:

```bash
export ANTHROPIC_API_KEY=...
agentforge run examples/agents/anthropic-coder.yaml \
  --goal "Create fizzbuzz.py and a test for it, then run the test" \
  --eval '{"type": "command", "command": "python3 -m pytest -q"}'
```

The real-model example agents run commands in the Docker sandbox using an
image with Python, git and pytest. Build it once:

```bash
docker build -f docker/sandbox.Dockerfile -t agentforge-sandbox:latest .
```

(or switch `sandbox.kind` to `local` for trusted experiments on your own
machine — the local sandbox provides no isolation).

## Creating an agent

Agents are YAML/JSON documents validated by `AgentConfig`:

```yaml
name: my-coder
model:
  provider: anthropic          # anthropic | openai | openrouter | gemini | opencode-go | local | scripted
  model: claude-opus-5
  max_tokens: 16000
  # stream: true               # live model output (CLI, SSE, dashboard); docs/observability.md
  # api_key_env: MY_KEY_VAR    # defaults to the provider's standard variable
system_prompt: |
  You are a careful software engineer...
tools: [filesystem, terminal, git, memory]   # toolsets or individual tool names
tool_settings:
  http_request: {allowed_hosts: ["api.example.com"]}
limits: {max_steps: 30, timeout_seconds: 900, max_tool_calls: 100}   # optional: max_total_tokens
retry: {llm_max_attempts: 4, evaluation_retries: 1}
planner: {strategy: react}      # or plan_execute
memory: {persist: true, recall_limit: 5}
sandbox: {kind: docker, image: agentforge-sandbox:latest, network: none, memory: 1g}
approval: {require_for: [process:exec, network], timeout_seconds: 3600}
```

More examples in [`examples/agents/`](examples/agents). Store agents for the
API/dashboard with `agentforge agents create my-coder.yaml` or
`POST /api/v1/agents`.

## Running agents

- CLI: `agentforge run AGENT.yaml --goal "..." [--eval SPEC]...` prints a live
  trace and a summary; exit code is non-zero if the run or its evaluation fails.
- API: `POST /api/v1/runs {"agent_id": "...", "goal": "...", "evaluators": [...]}`
  returns immediately; follow with `GET /api/v1/runs/{id}` or the SSE stream
  `GET /api/v1/runs/{id}/events`. `POST /runs/{id}/cancel` stops a run;
  `POST /runs/{id}/rerun` reproduces it from its stored config snapshot.

## Tools

| Toolset | Tools | Permissions |
|---|---|---|
| `filesystem` | `read_file`, `write_file`, `edit_file`, `list_directory`, `search_files` | `fs:read`, `fs:write` |
| `terminal` | `run_command` | `process:exec` |
| `git` | `git_status`, `git_diff`, `git_log`, `git_commit`, `git_branch` | `git:read`, `git:write` |
| `http` | `http_request` (public hosts only, optional allowlist) | `network` |
| `github` | `github_get_repository`, `github_list_issues`, `github_get_issue`, `github_comment_issue`, `github_create_pull_request` (draft) | `github:read`, `github:write` |
| `memory` | `remember`, `recall` | `memory` |

`agentforge tools` lists them with schemas. Operators can deny permissions
globally (`AGENTFORGE_DENIED_PERMISSIONS=network,github:write`). Custom tools
plug in via the `agentforge.tools` entry-point group — see
[docs/tools.md](docs/tools.md).

### Human approval for sensitive tools

Set `approval.require_for` on an agent to a list of permissions (`fs:write`,
`process:exec`, `network`, `git:write`, `github:write`, ...); a run pauses
(`status: awaiting_approval`) before any tool call needing one of them,
instead of executing it. Resolve it with:

- API: `GET /api/v1/runs/{id}/approvals` lists pending calls;
  `POST /api/v1/runs/{id}/approvals/{call_id} {"approved": true, "reason": "..."}`
  decides one and lets the run continue. The dashboard's run page shows the
  same as a "Pending approval" card with Approve/Deny buttons.
- CLI (`agentforge run`, which executes in the same process): prompts on the
  terminal; without a TTY it auto-denies so the run cannot hang unattended.

A denial fails only that tool call (the agent sees why and can try something
else); the run keeps going. Unanswered after `approval.timeout_seconds`
(default 1h) is treated as a denial too.

![A run paused at the approval gate](docs/screenshots/run-approval-light.png)

## Memory

- **Short-term**: the conversation window; old large tool outputs are
  compacted beyond `memory.keep_recent_messages`.
- **Persistent agent memory**: with `memory.persist: true`, a summary of every
  run is stored; relevant memories are recalled into the system prompt of
  later runs. Agents can also use `remember`/`recall` explicitly.
- **Search** is lexical (BM25-style) by default. `memory.search: vector` or
  `hybrid` ranks by embedding similarity instead, once the operator has
  configured an embedder (`AGENTFORGE_MEMORY_EMBEDDER`): a built-in offline
  hashing embedder, which matches word forms and not meaning, or an
  OpenAI-compatible `/embeddings` endpoint, which is tested against a mock
  only. Vector search is brute force over an agent's most recent 1 000
  memories; there is no vector index. `agentforge memory list|search|add`
  inspects an agent's memory. See [docs/memory.md](docs/memory.md).

## Evaluation

Evaluators produce a pass/fail and a score in [0, 1]; the run's evaluation is
the weighted mean, and it passes when all *required* evaluators pass.

| Type | Checks |
|---|---|
| `completed` | the agent finished with a final answer |
| `command` | a command (e.g. the test suite) exits with the expected code |
| `file_exists`, `file_contains` | workspace state |
| `output_contains`, `output_matches` | the final answer |
| `max_steps`, `tool_used` | efficiency / behaviour |
| `llm_judge` | a separately configured judge model scores against a rubric |
| `python` | your own `Evaluator` subclass |

Run metrics (duration, steps, LLM calls and retries, tool calls and success
rate, errors, tokens, estimated cost) are computed only from recorded data.
See [docs/evaluation.md](docs/evaluation.md).

## Benchmarks and experiments

A suite defines tasks with an initial state, allowed tools, expected
behaviour, success criteria (evaluators), timeouts and step budgets:

```bash
agentforge bench run examples/benchmarks/starter.yaml -a examples/agents/anthropic-coder.yaml -r 3
agentforge experiment run examples/experiments/model-comparison.yaml
```

Results include pass rates with 95% Wilson confidence intervals, score
spread, duration, steps, tokens and cost.

Improve an agent from a baseline benchmark:

```bash
agentforge bench run dogfood/benchmarks/coding.yaml -a MY_AGENT.yaml --save-agent -r 3
agentforge improve run <benchmark-id>      # analyse → propose → new version → re-benchmark → compare
agentforge improve history my-agent
``` Experiments compare variants of a
base config (model, prompt, tools, planner, limits) against the first variant.
Results describe those configurations on that suite — they are not general
model rankings. See [docs/benchmarks.md](docs/benchmarks.md).

## CI regression gate

```bash
agentforge bench run SUITE.yaml -a AGENT.yaml --json > candidate.json
agentforge bench gate --baseline baselines/accepted.json --candidate BENCH_ID
```

The baseline is explicit (a committed report from `bench report --out`, or a
stored run id). The gate exits **0** when nothing regressed, **1** on a
regression (overall or per-task pass-rate drop, mean-score drop, optional
floor; by default any drop fails) and **2** when it cannot decide (missing or
invalid input, different suite or task definitions, offline vs real results,
unfinished benchmark, infrastructure failure) — an error is never a pass.
[`.github/workflows/agentforge-regression.yml`](.github/workflows/agentforge-regression.yml)
is a working GitHub Actions example. Details:
[docs/regression-gate.md](docs/regression-gate.md).

## Real-model validation

Small-scale, and documented in full in
[docs/REAL_MODEL_BENCHMARK.md](docs/REAL_MODEL_BENCHMARK.md). All runs through
OpenCode Go, one run per task, no retries.

- **Multi-model execution** — 5 models (`deepseek-v4.1-flash`,
  `mimo-v2.6-flash`, `muse-spark-1.3-contributor`, `glm-5.3-flash`,
  `kimi-k2.7-code`) × 2 existing dogfood tasks: 10 task executions, all passed.
  The benchmark was intentionally small, and its tasks turned out too easy to
  differentiate the models.
- **Hard benchmark** — `dogfood-hard` v1 (4 tasks with hidden and
  mutation-based checks), validated offline; `deepseek-v4.1-flash` passed the
  two tasks it was run on (one run each — also a limited sample).
- **Improvement loop on a real model (controlled)** — the same model with a
  deliberately tight, documented step limit (8) failed `ledger-root-causes` at
  the step limit; AgentForge classified the failure, proposed
  `limits.max_steps: 8 → 25`, stored v2, re-ran the identical task, and v2
  passed; comparison verdict `inconclusive` (one run each).

What this is not: the demonstrated improvement is a **configuration** change
that removes a constraint chosen for the demonstration — **not evidence of the
model learning** or becoming more capable. The sample is far too small for
model rankings or significance. Cost was not available from OpenCode Go and
is reported as NOT AVAILABLE. OFFLINE (scripted) and REAL results are stored
and reported separately and never combined. Larger benchmark studies (more
tasks, repeats and models) are future work.

## Dashboard

A Next.js + TypeScript + Tailwind dashboard in [`web/`](web) (UI primitives
follow shadcn/ui conventions):

| Page | Shows |
|---|---|
| Dashboard | runs, active runs, evaluation pass rate, completion rate, known cost, recent runs, tool reliability, recent benchmarks |
| Agents / agent detail | stored configs, start a run with evaluators, the agent's runs |
| Runs / run detail | filterable run list; trace of every step (model turn, tool calls with arguments and outputs, evaluations, errors), metrics, config snapshot, cancel and re-run; live updates while running |
| Activity over time | on the dashboard home page: runs, tokens, known cost and mean run duration per UTC day for the last 7–90 days, with exact figures on hover and as a table. Runs with unknown pricing are counted separately, never as zero cost |
| Run comparison | tick two runs in the run list (or *Compare with original* on a re-run): metrics with differences, evaluator results by name, the settings that differ between the two config snapshots, and the tool calls step by step with the first point where the runs diverge. Two single runs, not a statistic — benchmarks and experiments give rates |
| Benchmarks / benchmark detail | suites and tasks, start a benchmark, history, per-task pass rates, results linked to runs, environment |
| Experiments / experiment detail | start an experiment, variant comparison with 95% intervals and deltas, per-task matrix |
| Improvement / agent improvement | agent versions with config diffs, benchmark runs split into offline and real, failure categories with evidence, improvement cycles (proposal, comparison, apply / evaluate / reject), improvement and experiment history |
| Repositories | inspect a GitHub repository, pick an issue, start an issue task |
| GitHub tasks | issue tasks with branch, commits and draft-PR links |
| Settings | API URL/key, providers, tools, evaluators |

```bash
agentforge serve                       # API on :8000
cd web && npm ci && npm run dev        # dashboard on :3000
```

All screenshots show OFFLINE demo data (scripted provider) and are regenerated
with `uv run python scripts/screenshots.py` (the walk-through recording above
with `--record`); they illustrate the dashboard, not model performance.

| Run list | Benchmark detail |
|---|---|
| ![Runs](docs/screenshots/runs-light.png) | ![Benchmark detail](docs/screenshots/benchmark-detail-light.png) |

| Run detail (dark) | Experiment comparison |
|---|---|
| ![Run detail](docs/screenshots/run-detail-dark.png) | ![Experiment](docs/screenshots/experiment-light.png) |

| Agent improvement (offline demo data) | Improvement overview (dark) |
|---|---|
| ![Agent improvement](docs/screenshots/improvement-agent-light.png) | ![Improvement](docs/screenshots/improvement-dark.png) |

Two runs side by side (the tour agent's failed and passed run of one task):

![Run comparison](docs/screenshots/run-compare-light.png)

## GitHub integration

```bash
export GITHUB_TOKEN=...   # repo scope
agentforge github issues owner/repo
agentforge github solve owner/repo 42 -a examples/agents/github-issue-solver.yaml \
  --test-command "pytest -q" --push --open-pr
```

The same workflow is available from the dashboard (*Repositories*) and the API
(`POST /api/v1/github/tasks`).

AgentForge clones the repository, creates `agentforge/issue-42-<slug>`, runs
the agent (which never sees the token), verifies commits and tests, and — only
if requested and the evaluation passed — pushes the branch and opens a
**draft** pull request. There is no merge capability. See
[docs/github.md](docs/github.md).

## Security

Agent output is untrusted. Use the Docker sandbox for anything but trusted
local experiments; the local sandbox provides no isolation. Secrets are kept
out of child processes and redacted from logs and records. Full model and
limitations: [SECURITY.md](SECURITY.md).

## What is tested

All tests are offline; the scripted provider stands in for models, and
provider adapters are exercised through the real SDKs over a mocked HTTP
transport. CI runs on every pull request:

| Check | What it covers |
|---|---|
| Unit, integration and end-to-end tests (Python 3.12 and 3.13) | runtime, tools, sandbox, memory, evaluators, benchmarks, experiments, improvement loop, regression gate, API and CLI — over 350 tests |
| The same integration and end-to-end tests against PostgreSQL 16 | storage and migrations on a real server, not only SQLite |
| Docker sandbox tests | the hardened container sandbox against a real Docker daemon |
| Model/migration drift test | Alembic migrations match the SQLAlchemy models |
| Documentation checks | the [tour](docs/tour.md) runs and matches its page; the screenshots match the script that produces them |
| Dashboard | ESLint, TypeScript, unit tests, component tests (React Testing Library), production build |
| Static checks | ruff, `mypy --strict` |
| Security | pip-audit, ruff security rules, gitleaks, CodeQL |
| Images | API, dashboard and sandbox images build; the API container is smoke-tested |

Not covered by CI: calls to real model providers. The small real-model
validation is a recorded, manual experiment (see
[Real-model validation](#real-model-validation)).

## Development

```bash
uv run ruff check . && uv run ruff format --check . && uv run mypy && uv run pytest
```

See [DEVELOPMENT.md](DEVELOPMENT.md) and the [documentation index](docs/README.md).

## Roadmap

See [ROADMAP.md](ROADMAP.md) and [TASKS.md](TASKS.md). v0.2.0 is released; the
project is in feature freeze while milestone 16 (portfolio-quality release:
tour, screenshots, documentation) is in progress.

## License

Apache-2.0.
