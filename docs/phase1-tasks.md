# Task list: Phases A, B, C and F

The scope is the Must items, finished by 31 January 2027 (D94). Phases D and E are future work.
The file keeps its old name because the loop and other docs point to it.

One task per branch/PR. **Order from here:** T4.12, T5.1, T5.2, T5.3, T8.1 (done in a
session), then the `auto` tasks in the loop. The team does the `human` tasks alongside. A task is done only when its acceptance checks
pass in CI. Track letters: A = fetcher and safety, B = detection, scoring, orchestrator,
C = web, test kit, CI. Spec references point to `docs/phase1-spec.md`.

## Phase A — Foundations (week 1). Gate G0: contract v1 tagged, CI green, wireframes agreed.
gate: G0 passed 2026-10-19

- [x] **T0.1 Repo skeleton (C).** Create the layout from `CLAUDE.md`, `.gitignore` (incl. `samples/`, `.env`, `*.db`), `.gitattributes` (binary fixtures), `.env.example`, `.python-version` (3.12), `uv` project in `backend/`, Vite React TS app in `web/`, `Makefile` with the targets listed in `CLAUDE.md` (stubs allowed).
  Accept: `make setup` succeeds on a clean clone; README "Quick start" section exists.
  mode: auto · verify: `make setup && make test` · depends: none
- [x] **T0.2 Config profiles (C).** `backend/app/core/config.py` with every variable in spec §4 (pydantic-settings), profile guard that refuses test/demo-only settings in `dev`/`prod`, WARNING log of active exemptions.
  Accept: unit tests for defaults, env override, and the profile guard.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_config.py -q` · depends: T0.1
- [x] **T0.3 Logging + `safe()` helper (A).** Plain `logging` setup; `safe(value)` strips control/ANSI characters and, for URLs, replaces query values with `REDACTED`.
  Accept: unit tests incl. signed-URL, ANSI-escape and RTL-override cases.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_safe_logging.py -q` · depends: T0.1
- [x] **T0.4 Contract models (B).** Pydantic models for request, `ScanResult`, error body, all enums (spec §2). Export OpenAPI to `backend/openapi.json`; `make openapi` generates `web/src/api/types.ts`.
  Accept: example JSON from spec §2 validates; unknown extra fields tolerated on the client side test.
  mode: pair · verify: `cd backend && uv run pytest tests/contract -q` · depends: T0.1
- [x] **T0.5 Reason-code registry (B).** `reason_codes.yaml` with every code in spec §8, loader + validator (prefixes, groups, weights ≥ 0, templates render).
  Accept: validator tests; a test that greps the backend for `[A-Z]+_[A-Z_]+` codes used in code and fails if any is missing from the registry.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_registry.py -q` · depends: T0.4
- [x] **T0.6 Database (C).** SQLAlchemy model `scans` (id, state, status, verdict, display_verdict, input_url, final_url, result_json, schema_version, engine_version, rules_version, created_at, completed_at); `create_all` on startup; WAL pragma.
  Accept: write/read round-trip test on a temp DB.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_db.py -q` · depends: T0.1
- [x] **T0.7 API + mock scanner (B).** `POST /api/scans` and `GET /api/scans/{id}` (spec §2) with a `MockExecutor` returning a fixed `UNSAFE` result after 300 ms; input error codes; `413`; CORS `*` without credentials; API binds to `127.0.0.1`.
  Accept: API tests for 202 → poll → done, 400 codes, 404 for an unknown id.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_api.py -q` · depends: T0.2, T0.3, T0.4, T0.5, T0.6
- [x] **T0.8 CI (C).** GitHub Actions: backend lint (ruff, mypy) + pytest with network disabled (`pytest-socket` or equivalent), web lint + tsc + vitest, contract check that `web/src/api/types.ts` is up to date with `openapi.json`, secret scanning.
  Accept: CI green on the skeleton.
  *Done 2026-10-17: all 4 jobs green on PR #1 (https://github.com/DivyeshKumarPamarthy/link-guard/actions/runs/39012343803).*
  mode: pair · verify: `make lint test` · depends: T0.1, T0.4
- [x] **T0.9 Docs scaffolding (all).** `docs/threat-model.md` (one page: assets, attackers, SSRF/DoS/XSS/log-leak mitigations, residual risks), `docs/limitations.md`, confirm or edit every **[CONFIRM]** item in the spec and record it in `docs/decisions.md`.
  Accept: no open **[CONFIRM]** without an owner and date in `decisions.md`.
  *Done 2026-10-19: owner Divyesh for all tracks (D16); C1–C6 confirmed (C3 via D15: the §7 format table is final).*
  mode: human · verify: none · depends: none
- [x] **T0.10 Wireframes + Tailwind tokens (C).** Team sketches the 7 screens listed in `docs/ui-style-guide.md` (paper or Figma, photos/exports into `docs/wireframes/`). Claude Code then sets up Tailwind with the guide's colour, type and radius tokens, light + dark, and a `/styleguide` dev-only page showing every verdict badge and the claimed-vs-actual panel with mock data.
  Accept: team approves wireframes; `/styleguide` renders all states in light and dark mode; contrast checked (WCAG AA).
  *Done 2026-10-19: tokens, components and `/styleguide` with contrast tests; wireframes for all 7 screens approved by the team (`docs/wireframes/draft-wireframes.md`, D32, D33).*
  mode: human · verify: `cd web && npm test` · depends: T0.1
- [x] **T0.11 Report skeleton + literature survey outline (team, no code).** Fill `docs/report-outline.md` chapter 1–2 headings with notes: problem statement, objectives, comparison with VirusTotal, Chrome Safe Browsing and URL expanders.
  Accept: supervisor has seen the problem statement and scope.
  *Marked done 2026-10-19 on Divyesh's confirmation that the team approved it. Draft notes for chapters 1–2 are in `report-outline.md`; the [VERIFY + cite] items still need sources before the final report.*
  mode: human · verify: none · depends: none

## Phase B, sprint 1 — Weeks 2–3

- [x] **T1.1 Demo server v1 (C).** `demo/` app with HTTP 8081 + HTTPS 8443, local test CA generation script (`demo/certs/`), endpoints from spec §11 needed by the fetcher: `/f`, `/big`, `/slow`, `/reset`, `/chunked`, `/gzip`, `/redirect/*`, `/status/*`, `/page`, `/empty`, and a "wrong host cert" HTTPS listener (for row 22).
  Accept: smoke tests hitting each endpoint directly.
  *Done 2026-10-19: 59 smoke tests (in-process + real sockets incl. both TLS listeners); wrong-cert listener on :8444 (D34). `/disguised`, `/cd`, `/index` come with the samples (T2.6) and detection (T1.5) work.*
  mode: auto · verify: `cd demo && uv run pytest -q` · depends: T0.1
- [x] **T1.2 URL validation + IP classification (A).** Parser, scheme/userinfo/port/length checks, host normalization (IDNA, trailing dot), strict IP-literal parsing (decimal/octal/hex/short/full-width), `Resolver` interface (system + static-hosts + fake for tests), classification with `ipaddress`, exemption logic (exact host:port, test/demo only).
  Accept: every SSRF table row in spec §5 that does not need a redirect passes with a socket guard asserting zero connections.
  mode: pair · verify: `cd backend && uv run pytest tests/ssrf -q` · depends: T0.2, T0.3
- [x] **T1.3 Pinned-TLS spike (A). Time-box: 2 days.** Prove a request to the validated IP with SNI + certificate verification against the original hostname, using the 8443 demo listener and the test CA. Record the chosen approach in `docs/decisions.md`; if the fallback is used, record the residual rebinding risk in `docs/limitations.md`.
  Accept: valid cert → 200; wrong-host cert → TLS error; resolver called exactly once.
  mode: pair · verify: `cd backend && uv run pytest tests/unit/test_pinned_tls.py -q` · depends: T1.1, T1.2
- [x] **T1.4 Redirect handling (A).** Manual redirects (max 5), relative Location, visited-set loop detection, full re-validation per hop, downgrade flag, hop records, rejected-at-hop with chain so far, non-HTTP targets (unsupported vs rejected per spec §6).
  Accept: remaining SSRF rows pass; unit tests for loop, too-many, downgrade, bad target.
  mode: pair · verify: `cd backend && uv run pytest tests/ssrf tests/unit/test_redirects.py -q` · depends: T1.2, T1.3
- [x] **T1.5 Detection on fixtures (B).** Signature table and `detect_type` for spec §7; claimed-name extraction incl. RFC 5987; extension chain analysis. Works on byte fixtures, no network.
  Accept: every format detected from inline byte fixtures in `backend/tests/unit/test_detect_type.py` (not generated samples; T2.6 checks those); Content-Disposition variants parsed safely.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_detect_type.py -q` · depends: T0.5
- [x] **T1.6 Web skeleton on the mock (C).** Home, submit, polling, report rendering from the mock, error states, all using the Tailwind tokens and layouts from the style guide.
  Accept: vitest for polling and the error states; renders a hostile filename `<img src=x onerror=alert(1)>` as text.
  mode: auto · verify: `cd web && npm run lint && npm run typecheck && npm test` · depends: T0.7, T0.10

## Phase B, sprint 2 — Weeks 4–5

- [x] **T2.1 Streaming fetch (A).** HEAD → GET-with-Range fallback, `Accept-Encoding: identity`, byte cap counting bytes actually read, total deadline + min throughput, Range verification (206 + Content-Range), ignore-Range handling, unexpected encoding, error-status mapping (401/403/429/404/410/5xx), one retry max for 429 with short Retry-After, empty body, interrupted stream, DNS and TLS errors. Returns `FetchResult` (spec §5).
  Accept: fetcher integration tests against the demo server for each endpoint; a 200 MB stream stops at 5 MB within seconds with stable memory.
  mode: pair · verify: `make test-backend` · depends: T1.1, T1.4
- [x] **T2.2 Mismatch checks (B).** All checks in spec §7 as separate functions with equivalence classes; DOCX/XLSX subtype via in-memory listing for full-scope ZIPs only.
  Accept: one positive and one negative test per check; clean samples of every format produce no mismatch codes.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_mismatch.py -q` · depends: T1.5
- [x] **T2.3 Scorer v1 + explanations (B).** Pure scorer (spec §9), outcome rules, scope, confidence, display verdict, headline (spec §3); golden tests.
  Accept: golden tests for thresholds 29/30/59/60, hard rule, grouping, unable vs risk precedence, partial never shows SAFE.
  mode: auto · verify: `cd backend && uv run pytest tests/golden tests/unit/test_scorer.py -q` · depends: T0.4, T0.5
- [x] **T2.4 Orchestrator + in-process executor (B).** Executor interface (JSON-compatible input/output), in-process executor running router → fetcher → detectors as an asyncio background task, `asyncio.Semaphore(LG_MAX_CONCURRENT_SCANS)`, waiting counter → 503 `SERVER_BUSY` above `LG_MAX_WAITING_SCANS`, overall timeout, state transitions persisted, output validated before scoring, `ANALYSIS_ERROR` on exceptions. No dedupe. May call a pass-through router stub; T3.1 replaces it with the real router.
  Accept: unit tests for busy (503), timeout, exception path; swapping `MockExecutor` for the real one is config only.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_orchestrator.py tests/unit/test_api.py -q` · depends: T2.1, T2.2, T2.3
- [x] **T2.5 Localhost-only exposure (A).** Default bind `127.0.0.1`; docker-compose publishes `127.0.0.1:8000:8000` (and the same for web and demo); README states the backend must not be exposed publicly and why.
  Accept: a test or CI check that fails if compose publishes any port without the `127.0.0.1:` prefix.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_compose_ports.py -q` · depends: T0.7, T1.1
- [x] **T2.6 Samples generator + report page (C).** `make_samples.py` (fixed seeds; hello PE generated by script), disguised variants; web report page complete (spec §10) including the claimed-vs-actual hex panel; first real endpoint wired by end of week 4. Adds `backend/tests/unit/test_detect_samples.py`, which runs the detector over the generated samples and is skipped when `samples/` is missing.
  Accept: `make samples` reproducible (hash-stable); report renders every field from a real result.
  mode: auto · verify: `make samples && cd backend && uv run pytest tests/unit/test_detect_samples.py -q && cd ../demo && uv run pytest -q && cd ../web && npm test` · depends: T1.1, T1.5, T1.6

## Phase B, sprint 3 — Weeks 6–7. Gate G1: all acceptance rows green, feature freeze for Phase B.
gate: G1 passed 2026-12-24

- [x] **T3.1 Router (A).** Input cleaning, `classify()` pure function, unsupported types, shortened detection, web-page detection (header + sniff), redirect-chain view model; P1: cloud-share hint, homograph flag. Replaces T2.4's pass-through router stub.
  Accept: table-driven tests covering the M3 edge cases in the reference plan.
  mode: auto · verify: `cd backend && uv run pytest tests/unit/test_router.py tests/unit/test_orchestrator.py -q` · depends: T1.4, T2.1, T2.4
- [x] **T3.2 Wire web to real backend (C).** Polling with backoff, REJECTED / UNSUPPORTED / UNABLE / busy screens, 360 px layout, keyboard and focus, dark mode. P1: localStorage recent-scans list.
  Accept: manual checklist in `docs/` passes; vitest for each screen.
  mode: auto · verify: `cd web && npm run lint && npm run typecheck && npm test` · depends: T1.6, T2.4, T2.6
- [x] **T3.3 Acceptance matrix e2e (C).** One pytest per row of spec §12 running the backend against the demo server with the test profile.
  Accept: all 22 rows green in CI with network disabled except loopback.
  mode: pair · verify: `make test-e2e` · depends: T2.4, T2.5, T2.6, T3.1
- [x] **T3.4 Contract-gap fixes (B).** Anything integration surfaced; regenerate types; note changes in `decisions.md`.
  Accept: `make check-openapi` green.
  mode: auto · verify: `make check-openapi && make lint test` · depends: T3.3
- [x] **T3.5 Log and error review (A).** No stack traces in responses; every log call that includes remote data uses `safe()`.
  Accept: `backend/tests/integration/test_log_safety.py` runs its own scans against the demo server, captures the logs and finds no raw query values, control characters or body bytes.
  mode: auto · verify: `cd backend && uv run pytest tests/integration/test_log_safety.py -q` · depends: T3.3

## Phases C and F, coding. May start before gates G2 and G3 (D100).

This section stands before the G2 section on purpose: the loop checks only the gates above a
task. It still needs G1. Every branch is merged by a person.

- [ ] **T5.1 Spike: what Chrome really does (C).** Must · 3 h. A throwaway branch that answers three questions: can the extension reach `127.0.0.1:8000`; how often does a small file finish before `pause()`; what survives when Chrome stops the extension.
  Files: throwaway branch, never merged; `docs/modules/extension.md` keeps the answers.
  Accept: every question has an observed answer, with the Chrome version. An answer that contradicts D95, D96 or D97 goes back to Divyesh.
  mode: pair · verify: none · depends: none
- [ ] **T5.2 Write the extension spec (all).** Must · 3 h. Follows D95, D96 and D98. One action and one message per case, the saved states and storage keys, the message names, who shows the notification, the exact permissions, and the manual checklist. It also fixes the extension's public `key` and ID; the private key never enters the repo.
  Files: `docs/extension-spec.md`, `docs/ui-style-guide.md`, `docs/threat-model.md`, `docs/decisions.md`.
  Accept: every value of `DisplayVerdict`, plus backend off, busy, scan not found, timeout, unknown value, "finished before the check", and `blob:`, `data:` and `file:` links, has exactly one action and one message.
  mode: pair · verify: none · depends: T5.1
- [ ] **T5.3 Only LinkGuard's own pages may call the API (B).** Must · 2 h. Follows D97. Replace CORS `*` with an allow-list and refuse any other `Origin` or `Host`.
  Files: `backend/app/main.py`, `backend/app/core/config.py`, `.env.example`, `backend/tests/unit/test_api.py`, and every doc that says CORS is open: `README.md`, `CLAUDE.md`, `AGENTS.md`, `docs/threat-model.md`, `docs/limitations.md`, `docs/phase1-spec.md`.
  Accept: a foreign page cannot create or read a scan; a foreign `Host` is refused; the web app, `make demo`, `make dev` and the extension's ID still work. No change to the JSON.
  mode: pair · verify: `make lint test` · depends: T5.2
- [ ] **T5.4 Extension skeleton and a fake `chrome` (C).** Must · 5 h. Read `docs/extension-spec.md` first. A manifest with the key, ID and permissions from the spec, an empty worker, and a small fake of the Chrome functions we use, so that tests need no browser.
  Files: `extension/manifest.json`, `extension/background.js`, `extension/tests/fake-chrome.js`, `extension/tests/manifest.test.js`, `docs/modules/extension.md`.
  Accept: a test pins the exact permission list, computes the ID from the key and compares it with the spec, and finds no remote script.
  mode: auto · verify: `test -s extension/tests/manifest.test.js && make test-ext` · depends: T5.2, T5.3
- [ ] **T5.5 `decide()`: result in, action out (B).** Must · 2 h. Read `docs/extension-spec.md` first. One pure function that returns resume, ask or cancel.
  Files: `extension/decide.js`, `extension/tests/decide.test.js`, `docs/modules/extension.md`.
  Accept: one test per display verdict listed in `backend/openapi.json`; an unknown or missing value always asks and never resumes.
  mode: auto · verify: `test -s extension/tests/decide.test.js && make test-ext` · depends: T5.4
- [ ] **T5.6 The download from pause to verdict (A).** Must · 10 h. Read `docs/extension-spec.md` first. Save the state, then pause, send, poll and act. After a restart, compare the saved state with Chrome's own download list. If the user acts, the user wins.
  Files: `extension/background.js`, `extension/state.js`, `extension/tests/fake-chrome.js`, `extension/tests/lifecycle.test.js`, `docs/modules/extension.md`.
  Accept: the fake worker is killed at every step and no download is lost or resumed by mistake; with the backend off the download stays paused; a file that finished first is reported as already saved and removed only when Unsafe; a `blob:`, `data:` or `file:` download is never paused and its link is never sent.
  mode: auto · verify: `test -s extension/tests/lifecycle.test.js && make test-ext` · depends: T5.3, T5.5
- [ ] **T5.7 Popup, notification and options (C).** Must · 5 h. Read `docs/extension-spec.md` first. The headline reason, the choice buttons, on/off and the backend address.
  Files: `extension/popup.html`, `extension/popup.js`, `extension/options.html`, `extension/options.js`, `extension/style.css`, `extension/manifest.json`, `extension/background.js`, `extension/tests/popup.test.js`, `docs/modules/extension.md`.
  Accept: a test compares words and colours with `web/src/components/verdicts.ts` and `web/src/index.css`; a hostile file name is shown as plain text; popup tests load `jsdom` from `web/`, with no new dependency.
  mode: auto · verify: `test -s extension/tests/popup.test.js && make test-ext` · depends: T4.12, T5.6
- [ ] **T8.1 Write the evaluation plan (all).** Must · 3 h. Follows D99. What counts as caught, missed and false alarm; "Unable to verify" gets its own column; the format of `demo/labels.json`; the columns of the table; the split into a development half and a final half.
  Files: `docs/evaluation.md`, `docs/decisions.md`.
  Accept: the split is written down before any result is seen. Every generated case is listed with its name, content, label, reason and half. The list has disguised cases, clean cases (honest installers and software ZIPs included) and cases we expect to miss. If the list is not complete, T8.3 becomes `pair`.
  mode: pair · verify: none · depends: T5.2
- [ ] **T8.2 `make results` (B).** Must · 5 h. Read `docs/evaluation.md` first. Runs the labelled set and writes one table: caught, missed, false alarms, unable, median and slowest scan time, commit and rules version. It uses the development half unless a person asks for the final half.
  Files: `backend/scripts/results.py`, `backend/tests/unit/test_results.py`, `docs/modules/results.md`.
  Accept: a small made-up input gives the exact expected table; "Unable to verify" is never counted as caught or as Safe; no test opens the final half.
  mode: auto · verify: `make lint-backend && cd backend && uv run pytest tests/unit/test_results.py -q` · depends: T8.1
- [ ] **T8.3 Labelled set (C).** Must · 5 h. Builds exactly the cases listed in `docs/evaluation.md`, all harmless and generated. `make samples` writes the development half only; the final half needs its own option and its own folder.
  Files: `demo/make_samples.py`, `demo/labels.json`, `demo/tests/test_make_samples.py`, `backend/tests/unit/test_detect_samples.py`, `docs/modules/samples.md`.
  Accept: every file has a label and a reason from the plan; the pinned hash and the expected rows are updated and no existing row is removed; no test reads or scores the final half; no new dependency.
  mode: auto · verify: `make samples lint-demo test-demo test-backend` · depends: T8.1

## Phase B, sprint 4 — Weeks 8–10. Gate G2: Phase 1 review/submission done.

- [x] **T4.8 Put D86 on `main` (A).** Merged in PR #26.
  mode: pair · verify: `make lint test check-openapi` · depends: none
- [x] **T4.9 Only the scorer may say Safe (B).** Merged in PR #25 (D88).
  mode: pair · verify: `make lint test` · depends: none
- [x] **T4.10 Refuse control characters in links (A).** Must · 2 h. Follows D87. Catch them in `check_target()`, before any DNS lookup, for the pasted link and for every redirect.
  Files: `backend/app/engine/fetcher/targets.py`, `backend/tests/ssrf/` (new rows shown to Divyesh first), `docs/phase1-spec.md`.
  Accept: `\x00`, `\x01`, `\x07` and `\x7f` in a path or query give a clear refusal with zero connections. Existing codes only.
  mode: pair · verify: `make test-ssrf && make test-e2e` · depends: none
- [ ] **T4.12 Say the real reason for a refusal (C).** Must · 2 h (moved up from Should, D100). Follows D89: one neutral label, "Not scanned", plus the real reason. The offline error names `make demo` too.
  Files: `web/src/components/verdicts.ts`, `web/src/screens/ReportScreen.tsx`, `web/src/screens/ErrorScreen.tsx`, `docs/ui-style-guide.md`.
  Accept: one web test per refusal code; the "protects your computer" text appears only for private addresses.
  mode: pair · verify: `make lint-web test-web` · depends: none
- [ ] **T4.13 Make the main docs match the code (all).** Must · 3 h. Covers the main docs below. A module note is corrected when its module changes.
  Files: `README.md`, `docs/phase1-spec.md`, `docs/threat-model.md`, `docs/limitations.md`.
  Accept: a teammate reads each one next to the code and finds nothing that is not true.
  mode: pair · verify: `make lint test` · depends: T4.10, T4.12
- [ ] **T4.14 Owners, reviews and gates (all).** Must · 2 h. Follows D91. Name the A, B and C owners and protect `main`.
  Files: `docs/decisions.md`, GitHub settings.
  Accept: a direct push to `main` is refused; a pull request needs green CI and one teammate's approval.
  mode: human · verify: none · depends: none
- [ ] **T4.15 Close the three open web checks (C).** Must · 2 h. Button wrap at 360 px, shortening of long links, keyboard focus.
  Files: `docs/web-manual-checklist.md`; `web/src/` only if a check fails.
  Accept: every box is ticked with the date and browser version.
  mode: human · verify: none · depends: none
- [ ] **T4.1 Bug fixes only.** No new Phase B features after G1. Tick it when the tasks it depends on are done.
  mode: human · verify: `make lint test` · depends: T3.1, T3.2, T3.3, T3.4, T3.5, T4.8, T4.9, T4.10, T4.12, T4.13, T4.15
- [ ] **T4.2 One-command demo.** Must · 5 h. `make demo` starts everything offline; demo script in `docs/demo-script.md` with expected results for each step. Left to do: "What to say" for each step, and one full run.
  mode: human · verify: none · depends: T4.1
- [ ] **T4.3 First rehearsal.** Must · 5 h. One full run with the network off. The backup video is made in T8.10.
  mode: human · verify: none · depends: T4.2
- [ ] **T4.4 Phase 1 report.** Must · 6 h. Corrections to the existing draft only: sources, names, counts, and the lines that must now say "future work" (D94). New material goes to T8.6.
  mode: human · verify: none · depends: T4.1
- [ ] **T4.7 First viva round.** Must · 14 h. Each owner presents their module notes to the others once; update the viva question bank with any question nobody could answer.
  mode: human · verify: none · depends: T4.4
- [ ] **T4.5 Fresh-machine check.** Must · 4 h. Someone who did not write the README starts the stack in under 15 minutes.
  mode: human · verify: none · depends: T4.2
- [ ] **T4.6 Tag `v1.0.0`.** Must · 1 h.
  Accept: the tag is on `main`, never an older commit; its notes list the Chrome extension as unfinished.
  mode: human · verify: none · depends: T4.3, T4.4, T4.5, T4.7, T4.14

## Phase C, finishing. Gate G3: a disguised .exe is blocked in Chrome, a clean file resumes by itself, nothing is lost when the extension restarts. Then feature freeze.

- [ ] **T5.10 Web polish pass (C).** Must · 5 h. Compare every screen with the style guide at 360 px and full width, light and dark.
  Files: `web/src/screens/`, `web/src/components/`, `docs/web-manual-checklist.md`.
  Accept: the checklist is run again and fully ticked; web tests stay green.
  mode: pair · verify: `make lint-web test-web` · depends: T5.2
- [ ] **T5.11 Real-Chrome checklist and demo (all).** Must · 5 h. Run the extension by hand, including a stopped worker, a browser restart and a stopped backend.
  Files: `docs/extension-manual-checklist.md`, `docs/demo-script.md`, `scripts/demo-chrome.sh`, `docs/modules/extension.md`.
  Accept: every row has a date, a Chrome version and a result; the gate's three points are shown live; ten normal downloads are counted to see how often the user is asked.
  mode: human · verify: none · depends: T5.6, T5.7, T5.10

## Phase F, results, report, demo. Gate G6: any teammate can explain any module, the demo takes under 10 minutes from one command, every number in the report comes from the results run.

- [ ] **T8.4 Tune on the development half (B).** Must · 3 h. Every changed weight needs Divyesh's decision. "No change" is a valid result.
  Files: `backend/app/registry/reason_codes.yaml`, `docs/phase1-spec.md`, `backend/tests/unit/test_registry.py`, `backend/tests/golden/`.
  Accept: each change names the cases it fixes and the cases it breaks; `rules_version` goes up when a weight changes.
  mode: pair · verify: `make lint test` · depends: T8.2, T8.3
- [ ] **T8.5 Final run on the final half (B).** Must · 2 h. Run once, after tuning has stopped.
  Files: `docs/results/`.
  Accept: the table is committed with its commit number, and nothing is tuned after it.
  mode: human · verify: `make results HALF=final` · depends: T8.4
- [ ] **T8.6 Report chapters that need no results (all).** Must · 10 h. Edit and extend the existing draft; every claim about another product has a source.
  Files: the report (kept out of the repo), `docs/report-outline.md`.
  Accept: a read-through finds no feature that is not in the code.
  mode: human · verify: none · depends: T8.1
- [ ] **T8.7 Results chapter, slides, final read (all).** Must · 7 h. Update the existing slides. Includes the statement on AI tools in the form the college asks for (D21).
  Files: the report and slides (kept out of the repo).
  Accept: every number is found in `docs/results/` or in the test output.
  mode: human · verify: none · depends: T8.5, T8.6
- [ ] **T8.8 Demo script, second version (C).** Must · 3 h. Add the extension steps to the first version, in under 10 minutes.
  Files: `docs/demo-script.md`.
  Accept: every step has an expected result from a live run and a sentence to say.
  mode: human · verify: none · depends: T5.11
- [ ] **T8.9 Two rehearsals (all).** Must · 9 h. The first with Wi-Fi off; the second timed, with someone from outside the team asking questions.
  Files: `docs/demo-script.md`, `docs/report-outline.md` (question bank).
  Accept: under 10 minutes, no step fails, every unanswered question goes into the question bank.
  mode: human · verify: none · depends: T8.8
- [ ] **T8.10 Backup video (C).** Must · 1 h. Record the second rehearsal.
  Files: kept out of the repo.
  Accept: it plays on a second laptop without internet.
  mode: human · verify: none · depends: T8.9
- [ ] **T8.11 Viva preparation (all).** Must · 18 h. Everyone explains modules they do not own, and makes one small live change in each.
  Files: `docs/report-outline.md`, `docs/modules/`.
  Accept: every module is explained without notes by at least one person who does not own it.
  mode: human · verify: none · depends: T5.11
- [ ] **T8.12 Fresh laptop, then tag `v2.0.0` (A).** Must · 4 h. A teammate installs everything from the README, including the extension.
  Files: `README.md`, `docs/modules/setup.md`.
  Accept: running in under 15 minutes on a laptop that has never had LinkGuard.
  mode: human · verify: `make lint test` · depends: T8.7, T8.10, T8.11
