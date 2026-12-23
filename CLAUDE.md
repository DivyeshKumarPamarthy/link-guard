# LinkGuard — project context for Claude Code

LinkGuard is a **college major project** built by a small student team. The goal is a complete,
reliable, visually polished, easy-to-demo application whose every part the team can explain in a
viva. Prefer simple, readable code over clever or enterprise-grade solutions.

LinkGuard checks a download link before the user downloads it. A user pastes a public
link; the backend safely fetches the response headers and the first bytes of the file,
works out what the file really is, and returns an honest, explained verdict
(SAFE / SUSPICIOUS / UNSAFE / UNABLE_TO_VERIFY) with reason codes.

**Deployment assumption: the backend runs on localhost only.** It is anonymous, has open CORS
(until T5.3, D97) and no rate limits by design (see `docs/decisions.md` D17–D18). Never bind it to a public
interface; any public deployment requires revisiting those decisions first.

**Roadmap** (`docs/roadmap.md`): A Foundations → B Core scanner + web app → C Chrome extension +
UI polish → D Torrent/ZIP inspection → E Known-threat lookup + hardened container → F Results,
report, demo. **Current goal (D94, D100): the Must items of Phases B, C and F, finished by
31 January 2027.** Phases D and E are future work: do not build anything from them. A new
dependency needs a decision first.

## Read these before working

| File | What it holds | When to read |
| --- | --- | --- |
| `docs/roadmap.md` | Phases A–F with Must / Should / Nice labels | To know what is in or out of scope |
| `docs/phase1-spec.md` | Contract v1, module requirements, scoring tables, SSRF table, acceptance matrix | Before any task |
| `docs/ui-style-guide.md` | Colours, type, verdict badges, screen layouts, copy rules | Before any web UI work |
| `docs/phase1-tasks.md` | Ordered task list with acceptance criteria | Pick the next task, in the order given at its top |
| `docs/decisions.md` | Decisions already made + open ones | Before making any design choice |
| `docs/decision-policy.md` | What the mentor decides alone and what goes to Divyesh | Before asking any question |
| `docs/report-outline.md` | Report chapters and viva question bank | When a module is finished (add its notes) |
| `docs/modules/_template.md` | Template for the "how this module works" note | After every task |
| `docs/reference/linkguard-implementation-plan.html` | Original plan with ~113 Phase 1 edge-case tables (M1–M7) | When implementing a module: its edge cases are test cases |

If the spec and the original plan disagree, **the spec wins** (it fixes known contradictions
in the plan). If something is unspecified, consult the mentor (see "Questions and the mentor").

## Non-negotiable rules

Safety
- Downloaded bytes are NEVER executed, imported, decompressed beyond caps, or written to a path derived from remote data.
- Only `backend/app/engine/fetcher/` may open outbound connections to user-supplied URLs. Nothing else may.
- SSRF checks run on the initial URL AND on every redirect hop. Classify RESOLVED addresses, never hostnames. Reject if ANY resolved address is non-public (`ipaddress` `.is_global`, IPv4-mapped and NAT64 IPv6 judged by their IPv4 part; `::/96`, site-local and multicast never contacted: D40).
- Connect to the already-validated IP (pinned). Never resolve twice for one hop.
- TLS verification is never disabled. `trust_env=False` on every HTTP client.
- All remote data (URLs, filenames, headers) is hostile: escape on display, strip control characters in logs, redact query-string values in logs and shared views.
- Secrets only from environment variables. Never commit `.env`.
- The API binds to `127.0.0.1`. In docker-compose, publish ports as `127.0.0.1:8000:8000`, never `8000:8000`.

Honesty (verdict logic)
- Missing evidence is never evidence of safety. Failures → `UNABLE_TO_VERIFY`, never `SAFE`.
- Positive evidence of risk beats missing evidence.
- No negative weights, ever.
- A clean partial scan is displayed as "No issues found in the checked part" (`display_verdict = NO_ISSUES_IN_CHECKED_PART`), never plain "Safe".
- Every result states what was actually read (scope).

Engineering
- The scorer is a pure function: no clock, randomness, network or I/O.
- Every tunable number (caps, timeouts, ports, weights, thresholds) comes from config or the reason-code registry, never hard-coded.
- Every reason code lives in `backend/app/registry/reason_codes.yaml`. A code used in code but missing from the registry must fail tests.
- Tests never touch the real internet. Everything runs against the local demo server or fakes.
- Small, focused functions; each detection check is a separate testable function.
- Explainable code: plain functions and dataclasses/Pydantic models, descriptive names, a short
  docstring saying WHY each check exists. No metaprogramming, plugin frameworks, dependency-injection
  containers or abstraction layers "for later". The team must be able to defend every line in a viva.
- Offline demo: no CDN fonts, scripts or images. Fonts come from npm (`@fontsource/*`).

## Stack (pinned — do not substitute)

- Backend: Python 3.12, FastAPI, Pydantic v2, httpx, idna, SQLite via SQLAlchemy 2 (`create_all` on startup, WAL pragma only, no migrations tool), pytest + pytest-asyncio. Dependency management: `uv` with `uv.lock`.
- Web: React + Vite + TypeScript + Tailwind CSS (tokens from `docs/ui-style-guide.md`), fonts via `@fontsource/ibm-plex-sans` and `@fontsource/ibm-plex-mono`, types generated from the backend OpenAPI with `openapi-typescript`, plain `fetch`, Vitest + React Testing Library. No component library.
- Demo server: separate small Starlette/FastAPI app under `demo/`.
- Chrome extension: Manifest V3, plain JavaScript, no build step, tests with `node --test` (D98).
- Dev: docker-compose for backend + web + demo server. CI: GitHub Actions.
- Optional: `python-magic` for logging-only second opinion; the app must work without libmagic.

## Repository layout (target)

```
backend/
  app/
    api/            # FastAPI routers, request/response handling, busy guard
    contract/       # Pydantic models = the API contract (source of OpenAPI)
    core/           # config (profiles: dev, test, demo, prod), logging + safe() helper
    orchestrator/   # scan lifecycle, semaphore + busy guard, executor interface, in-process executor
    engine/
      router/       # input cleaning, link classification (M3)
      fetcher/      # SSRF-safe fetcher (M2) — the ONLY outbound path
      detect/       # file-type detection and mismatch checks (M4)
      scoring/      # scorer v1 (M5), explanation/headline builder
    registry/       # reason_codes.yaml + loader/validator
    db/             # SQLAlchemy model for scans, session
  tests/            # unit/, contract/, ssrf/, golden/, e2e/
demo/               # demo server + make_samples.py (samples generated, never committed)
web/                # React app
extension/          # Chrome extension (Phase C), plain JavaScript, with its tests
docs/               # roadmap, spec, tasks, decisions, style guide, report outline,
                    # limitations, threat model, modules/ (one note per module), reference/
.github/workflows/ci.yml
docker-compose.yml
.env.example
```

## Architecture in one paragraph

`API` validates input, then hands the scan to the `Orchestrator`, which stores the row
(`state=queued`) and runs it through an `Executor` interface. In Phase 1 the executor is
in-process: an asyncio background task gated by `asyncio.Semaphore(4)`; if more than
`LG_MAX_WAITING_SCANS` are already waiting, `POST` returns `503 SERVER_BUSY`. No dedupe, no
cache: every scan is fresh. The executor runs Router → Fetcher → Detectors and returns raw
findings, hops, scope and timings as JSON-serialisable data. The orchestrator validates
that output, runs the scorer, stores the result (`state=done`). Clients poll
`GET /api/scans/{id}`. A container runner (Phase E, future work) could replace the executor
WITHOUT changing the API, contract, scorer or web app — keep that seam clean (executor input and
output must be plain JSON-compatible models, no shared in-memory objects).

## Commands (create these; keep this section current)

```
make setup        # uv sync; npm ci in web/
make dev          # docker-compose up (api :8000, web :5173, demo :8081/:8443/:8444)
make demo         # the demo, one command, no Docker: demo server + api (demo profile) + web with demo links (D85)
make demo-server  # demo server only: HTTP :8081, HTTPS :8443, wrong-cert HTTPS :8444
make test         # backend pytest (no internet) + web vitest + demo smoke tests + loop unit tests + extension tests
make test-ext     # extension tests only (node --test)
make results      # results table on the labelled set (built in T8.2)
make test-ssrf    # SSRF table only
make test-e2e     # acceptance matrix against the demo server
make samples      # regenerate samples via demo/make_samples.py
make openapi      # export OpenAPI + regenerate web/src/api/types.ts
make check-openapi # fail if openapi.json / types.ts are out of date (writes nothing)
make test-loop    # unit tests for the automation loop (scripts/loop.py, docs/loop/README.md)
make lint         # ruff + mypy (backend, demo), eslint + tsc (web)
```

## How to work in this repo

1. Take the next task in the order given at the top of `docs/phase1-tasks.md`. Do one task per branch/PR.
2. Write or extend tests first (edge-case rows from the original plan become test cases).
3. Implement; run `make lint test`. Never mark a task done with failing or skipped tests.
4. Update `docs/phase1-tasks.md` (tick the box), and `docs/decisions.md` / `docs/limitations.md` when relevant.
5. Create or update `docs/modules/<module>.md` from the template: what it does, inputs/outputs,
   how it works in 5–10 lines, how it is tested, known limits, likely viva questions.
6. Stop and summarise the change for the human owner to review. Do not start the next task unasked.
7. If a change touches the contract, bump nothing silently: update models, regenerate OpenAPI and web types, update contract tests, and note it in `docs/decisions.md`.

## Questions and the mentor

- Before asking Divyesh a question, consult the `mentor` subagent (`.claude/agents/mentor.md`,
  read-only), which follows `docs/decision-policy.md`. Ask Divyesh only if it escalates.
- Record every mentor decision in `docs/decisions.md` with status `mentor-default`, and append
  it to `docs/loop/digest.md` under today's date (task, question, decision, rationale).
- Still stop and show Divyesh: (a) new or changed security tests (SSRF, e2e) before
  implementing against them; (b) the end of a task.
- Loop runs (`scripts/loop.py`) consult the mentor automatically; see `docs/loop/README.md`.

## Do not

- Add authentication, user/client identity, scan history endpoints, caching, retention jobs,
  rate limiting, queues (Redis/Celery), metrics, health probes or circuit breakers. These were
  cut on purpose (D17).

- Build anything from Phases D and E (reputation APIs, ZIP/torrent/PE/PDF parsing, container hardening): future work (D94).
- Add features the docs do not ask for. Put ideas in `docs/roadmap.md` under "Ideas / future work".
- Use `dangerouslySetInnerHTML` or render any scanned URL as a clickable link.
- Add a global "allow private addresses" switch. The demo exemption is per (hostname, port), demo/test profile only.
- Retry loops beyond a single retry; follow HTML/JS redirects; decode response bodies beyond the byte cap.
- Commit binaries or real installers to the repo.

## Agent skills

### Issue tracker

Issues live in GitHub Issues on `DivyeshKumarPamarthy/link-guard`, managed with the `gh` CLI. See `docs/agents/issue-tracker.md`.

### Triage labels

Default vocabulary: `needs-triage`, `needs-info`, `ready-for-agent`, `ready-for-human`, `wontfix`. See `docs/agents/triage-labels.md`.

### Domain docs

Single-context: `GLOSSARY.md` and `docs/adr/` at the repo root (created lazily), with `docs/decisions.md` as the existing decision record. See `docs/agents/domain.md`.
