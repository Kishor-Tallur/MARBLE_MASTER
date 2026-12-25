# MARBLE MASTERS – Development Audit

Audit date: 2026-12-26

## Authoritative current-status summary (Stage 2.3)

- Latest complete Python unittest run: 34 passed, 0 failed.
- Desktop headless startup passed.
- JavaScript syntax checks passed.
- Browser hint/worker integration passed in a Playwright session.
- Worker benchmark: center untargeted completed; center target-aware did not
  complete under the documented 900,000-node/12-second default and reached
  `node_limit`; generated 4/8/12 fixtures completed within the suite.
- Campaign manifest validator exists and is reusable, but no campaign manifest
  or 100-level campaign exists.
- Optimality and uniqueness remain unproved.
- Final Stage 2.3 decision: campaign readiness remains
  **CONDITIONALLY READY – SPECIFIC BLOCKERS REMAIN** until campaign-scale
  target-aware worker budget/performance is accepted.

## Stage 2.4 – Target-aware worker optimization (2026-12-26)

Baseline target-aware center-empty: 900,000 explored, 3,018,205 memo hits,
899,977 failed states, approximately 4.253 seconds in the VM harness, and
`node_limit`.

Evaluated:

- Target-aware destination-distance move ordering: implemented. It is a
  heuristic only for search order and cannot reject solutions.
- Target-state terminal check: retained.
- Symmetry canonical failure pruning: evaluated and removed. It reduced
  explored count in one run but reached timeout at 12 seconds and added costly
  canonicalization; not retained.
- Nested BigInt memo keys: implemented. This removes string-key construction
  and improved target-aware runtime in the harness.

Before/after center-target benchmark:

| Implementation | Completed | Explored | Memo hits | Runtime |
|---|---|---:|---:|---:|
| Baseline string memo/no target ordering | No | 900,000 | 3,018,205 | 4.2532 s |
| Target ordering | Yes | 837,326 | 2,743,578 | 9.6569 s |
| Target ordering + nested BigInt memo | Yes | 837,326 | 2,743,578 | 8.7233 s |

The default remains 900,000 nodes / 12 seconds. The optimized center target
search completes under the node budget in the harness but is close to the
timeout in VM observations. Worker target-aware center runtime can vary and
should not be treated as a worst-case guarantee.

Final Stage 2.4 regression:

- Python unittest: 34 passed.
- JavaScript syntax: PASS.
- Desktop headless: PASS.
- Browser shared-server hint request: PASS in Playwright.
- Worker target-aware center harness: completed in one 837,326-node run.

## 1. Executive summary

The repository is a runnable prototype with a Pygame desktop shell and a
standalone browser implementation. The desktop and browser both contain
English Classic marble-solitaire gameplay. There is no campaign manifest,
profile database, account/profile UI, or payment/backend implementation in
the project. Firebase browser code exists, but the supplied Firebase
configuration is empty. Solution playback is intentionally locked in the
current desktop and browser source.

The available automated suite passes, headless desktop startup passes,
JavaScript syntax checks pass, and the browser server serves the application.
No browser gameplay automation or manual browser interaction was executed,
and Firebase/Razorpay operation was not testable.

## 2. Project architecture

- `engine/board.py`: board geometries and orthogonal movement graph.
- `engine/state.py`: immutable occupancy set, move validation/application,
  and legal-move enumeration.
- `engine/bitboard.py`: bitmask conversion and move helpers.
- `solver/search.py`: memoized DFS and target-aware search.
- `generator/level_generator.py`: deterministic reverse-generation utility.
- `interface/app.py`: Pygame application shell and English Classic gameplay.
- `systems/audio.py`: desktop sound manager.
- `web/game.js`: browser gameplay.
- `web/solver-worker.js`: browser worker solver.
- `web/firebase-config.js`: Firebase configuration (currently empty).
- `web/firebase-sync.js`: optional Firebase browser auth/Firestore module.
- `tests/test_app_shell.py`: 34 current unittest cases (historical snapshots
  have smaller counts and are preserved as milestones below).
- `setup.ps1`, `diagnostics.py`, launch and test batch files.

## 3. Overall completion and calculation method

The audit uses 11 equal major domains, each scored out of 4:

- 4 = substantially implemented and verified
- 3 = substantially implemented, with limited manual verification or minor gaps
- 2 = substantial partial implementation
- 1 = minimal/mostly incomplete
- 0 = absent or effectively unusable

Scores:

| Domain | Score / 4 | Rationale |
|---|---:|---|
| Core engine | 3 | Rules and shell are testable; desktop and browser parity/manual edge cases need verification |
| Puzzle generator | 2 | Deterministic reverse generation exists; campaign-level validation and duplicate/difficulty infrastructure are absent |
| Solver | 2 | Memoized DFS exists and tests pass for known positions; target/move optimality and independent campaign validation are limited |
| Campaign/levels | 0 | No 100-level manifest or level-selection/progression implementation found |
| Player profiles | 1 | Browser Firebase skeleton exists, but no real profile system/database/UI and config is empty |
| Payment/premium | 0 | No Razorpay/backend/payment verification/entitlements found |
| Browser | 3 | Server serves app; substantial gameplay code exists; no browser interaction automation/manual verification |
| Pygame desktop | 3 | Headless and unit tests pass; prior GUI launches need manual confirmation and resizing/error handling need audit |
| Graphics/audio | 2 | Procedural Pygame/browser UI exists; original external asset set/loading/audio completeness unknown |
| Persistence/settings | 1 | Browser best-result/local-state code may exist, but SQLite/profile/settings/purchased-solution persistence is absent |
| Installation/deployment | 3 | Setup/diagnostics and launchers exist and environment checks pass; PowerShell execution and deployment are partially environment-dependent |

Total: 20 / 44 = **45.5%** by this explicitly defined equal-domain rubric.

This is not a claim of exact product completeness; it is an evidence-based
status score. Partial credit is assigned for runnable/prototype code.

## 4. Feature-wise status

### 4.1 Core Game Engine

Statuses:

- English Classic 33-hole board: **COMPLETED AND VERIFIED** by unit test.
- Board geometry: **COMPLETED AND VERIFIED** for included shapes.
- Move detection/application: **COMPLETED AND VERIFIED** for core tests;
  geometry-boundary validation should be hardened.
- Marble selection/movement/removal desktop shell:
  **[?] NEEDS MANUAL VERIFICATION**.
- Remaining marble/move counters: **[~] PARTIALLY IMPLEMENTED**.
- Win/loss/no-moves detection: **COMPLETED AND VERIFIED** for a few positions.
- Undo/restart: **COMPLETED AND VERIFIED** for undo/restart tests.
- Pause/resume/timer: **[~] PARTIALLY IMPLEMENTED**; code exists,
  behavior needs manual verification.

### 4.2 Puzzle Generator

- Seeded reverse generation: **COMPLETED AND VERIFIED** for deterministic
  replay test.
- Level-specific generation: **NOT IMPLEMENTED**.
- Guaranteed campaign solvability: **NOT IMPLEMENTED**.
- Difficulty calculation: **NOT IMPLEMENTED**.
- Duplicate detection: **NOT IMPLEMENTED**.
- Independent generated-level validation: **NOT IMPLEMENTED**.

### 4.3 Mathematical Solver

- The Python solver is memoized depth-first search over occupancy tuples.
- Target-aware search exists.
- It is not established as minimum-move or unique-solution search.
- Solution verification is partly covered by replay tests.
- Dead-state caching is not an explicit separate implementation.
- Search cancellation/symmetry/alternate-board metrics are not established.
- Solution playback in desktop/browser is locked, so no playback integration
  should be considered complete.

### 4.4 Campaign and Levels

No campaign manifest or 100-level system was found. **NOT IMPLEMENTED**.
Playable level count: **0 independently verified campaign levels**.

### 4.5 Player Profile and Progression

- Guest profile: **NOT IMPLEMENTED**.
- Google/email login: Firebase skeleton exists; credentials blank and live
  authentication not verified.
- Profile/statistics: **NOT IMPLEMENTED**.
- Local persistent profile: no SQLite implementation found.
- Cross-device synchronization: Firebase code skeleton only.

### 4.6 Payment and Premium

**NOT IMPLEMENTED.** No Razorpay SDK/backend, ₹29 order/entitlement,
signature verification, webhook, duplicate prevention, refund/purchase
history, or premium viewer was found. Desktop/browser solution controls are
locked, not monetized.

### 4.7 Browser

- Responsive HTML/CSS: **[~] PARTIALLY IMPLEMENTED**; needs visual/manual test.
- Board/game interaction: substantial code; no browser automation executed.
- Worker solver: code exists; syntax passes; solve correctness not
  browser-tested.
- Solution playback: intentionally locked; not complete.
- Local storage/best score: code may exist; persistence test/manual browser
  verification required.
- Firebase: configuration blank.

### 4.8 Pygame Desktop

- Headless launch: **COMPLETED AND VERIFIED**.
- Unit tests: **COMPLETED AND VERIFIED**.
- Window/resizing/input/UI/sound/pause/timer: code exists;
  **NEEDS MANUAL VERIFICATION**.
- The prior audit process did not establish a sustained foreground GUI process
  in an available headless/session environment.

### 4.8 Graphics and Audio

- Procedural Pygame/browser graphics: **[~] PARTIALLY IMPLEMENTED**.
- External original assets: no substantial asset set found.
- Sound manager: code exists; device/audio behavior needs manual verification.
- Victory/defeat/loading/payment graphics: incomplete/unknown.

### 4.9 Persistence and Settings

No SQLite player save implementation or settings system was found.
Browser local storage and Firebase Firestore skeleton may provide partial
persistence; they require tests/manual verification.

### 4.10 Installation and Deployment

- Python 3.15.2, Pygame-ce 2.5.8 and requirements pass current environment
  checks.
- `setup.ps1` was executed successfully during prior work and diagnostics pass.
- `run_game.bat`, `run_web.bat`, test and diagnostics launchers exist.
- Local browser server served HTTP 200.
- README should be checked against source; it appears broader than implemented
  and can overstate product status.

## 5. Executed test register

| Test | Command | Expected | Actual | Result |
|---|---|---|---|---|
| Dependency diagnostics | `.venv\Scripts\python.exe diagnostics.py` | Required files/dependencies healthy | All checks OK | PASS |
| Unit suite (historic audit snapshot) | `.venv\Scripts\python.exe -m unittest discover -s tests -v` | Snapshot count varies by milestone | Latest Stage 2.2: 32 passed | PASS |
| Desktop headless | `.venv\Scripts\python.exe main.py --headless` | Exit cleanly after one frame | Exit cleanly | PASS |
| JavaScript syntax: game | `node --check web/game.js` | Valid syntax | No error | PASS |
| JavaScript syntax: worker | `node --check web/solver-worker.js` | Valid syntax | No error | PASS |
| JavaScript syntax: Firebase | `node --check web/firebase-sync.js` | Valid syntax | No error | PASS |
| Local browser server | `python -m http.server 8765 --bind 127.0.0.1 --directory web` | HTTP 200 | HTTP 200 | PASS |
| Browser gameplay | Not available in audit tooling | Board interaction | Not executed | NOT RUN |
| Firebase | Blank config/no credentials | Real test auth unavailable | Not executed | NOT RUN |
| Payment | No integration | Test-mode payment unavailable | Not executed | NOT RUN |

The unit suite is not sufficient to validate browser gameplay, persistence,
Firebase, payments or all desktop GUI behavior.

## 6. Mathematical solver validation

Method: memoized DFS in `solver/search.py`, keyed by occupancy tuple plus
memoization of the full geometry call. Known English Classic center-empty
state test passes and returns a 31-move line.

Constraints:

- No independently implemented validator campaign is present.
- No proof of minimum move count or uniqueness.
- Target-aware search tests reach `(3,3)` for its test state.
- No explicit dead-state cache or symmetry reduction audit evidence.
- Reverse-generation replay test passes for a 12-marble generated state.

Do not describe the solution length or generated levels as optimal or
independently verified unless future searches establish that.

## 7. Installation and environment

Current environment:

- Python: 3.15.2 (meets 3.12+).
- Pygame-ce: 2.5.8 (meets requirement).
- Virtual environment: `.venv`.
- No missing project file reported by `diagnostics.py`.

Potential environment issues:

- `setup.ps1` uses `py` candidates and Python fallback; should be tested from
  a clean machine/clean environment.
- PowerShell execution policy may block scripts.
- A 3.15 environment is newer than the stated target 3.12+ and is not a
  substitute for Windows 3.12/3.13 validation.
- `run_web.bat` opens the browser before/alongside server startup; browser
  timing should be tested.
- README broader than implemented functionality can mislead users.

## 8. Security review

- Firebase config contains no secret values, but all required IDs are blank.
- Firebase code imports CDN modules and uses configured client credentials.
- No payment keys or backend are present, so there is no payment-secret
  exposure reviewable.
- Solution source is not securely controlled: desktop/browser source can
  potentially include or obtain solver code. Real entitlement enforcement
  requires a trusted backend and server-enforced retrieval.
- No secret `.env`/backend setup was found.
- Save/security hardening cannot be established without persistence backend.

## 9. Performance review

- Pygame and Python solver may be acceptable for the 33-hole prototype.
- Solver cache is bounded with `lru_cache(maxsize=100_000)` but geometry is
  part of the key and occupancy tuple is reconstructed.
- No cancellation, deadline or node budget is found in the public Python solver
  API.
- Browser solver Worker prevents browser UI blocking while solving.
- Campaign-scale and alternate-board performance are unmeasured.

## 10. Bug and issue register

| Issue ID | Problem | Category | Severity | Root cause | Affected files | Current behaviour | Expected behaviour | Required fix | Dependencies | Status |
|---|---|---|---|---|---|---|---|---|---|
| MM-001 | README describes a much larger delivered product than exists | Documentation | Medium | Scope/outcomes not reconciled | `README.md` | Prototype features presented alongside future roadmap | README distinguishes implemented vs planned | Update README with honest status | Audit approval | Open |
| MM-002 | Campaign 100 levels absent | Campaign | Critical | No level manifest/generation pipeline | `data/`, generator | No campaign | 100 validated unique levels | Build manifest/generator/validator | Solver/generator completion | Open |
| MM-003 | No profile/progression database | Profile | Critical | Profile milestone not implemented | `systems/`, `data/` | No persistent profiles | SQLite/local profiles and records | Implement profile/save system | Prioritized P0/P1 fixes | Open |
| MM-004 | Firebase auth/Firestore cannot operate | Profile | High | Config IDs blank | `web/firebase-config.js`, `web/firebase-sync.js` | Local fallback/no configured sync | Real optional Firebase auth/sync | Configure environment and test | Firebase project credentials | Open |
| MM-005 | No Razorpay/payment backend | Payment | Critical | Feature not implemented | repository-wide | Solution locked but not purchasable | Secure ₹29 purchase/entitlement | Implement backend/provider flow | Provider/account/backend | Open |
| MM-006 | Solution is locked but no user payment route | Monetization/UI | High | Previous lock request lacked checkout | desktop/web app | Locked control, no purchase prompt | Request Solution opens approved checkout | Implement selected checkout UX/backend | MM-005/provider decision | Open |
| MM-007 | Solver optimality/uniqueness not established | Solver | High | DFS checks/returns a line, not exhaustive metrics | `solver/search.py` | One feasible line may be used | Clearly label minimum/unique only after proof | Implement/verify metrics or relabel | Solver tests | Open |
| MM-008 | State move validation does not itself validate geometry | Engine | Medium | `can_move` checks occupancy, not board geometry | `engine/state.py` | Synthetic off-board/non-orthogonal moves could pass occupancy-only checks | Reject invalid/off-board moves | Validate coordinates, board membership, exact orthogonal graph edge, occupancy and state integrity | Engine refactor | Fixed |
| MM-009 | Browser gameplay not automated | QA | High | No browser test tooling/suite in repository | `web/`, tests | Syntax/server only | Interaction tests | Add browser tests | Tooling decision | Open |
| MM-010 | No independent campaign validator | Generator/Solver | Critical | Generator milestone not completed | `generator/`, `solver/` | Reverse replay only | Independent forward solve/replay every level | Build validator pipeline | Campaign model | Open |
| MM-011 | No 20-achievement system | Achievements | Medium | Not implemented | `systems/` | No achievements | Event-driven achievements | Implement | Profile/statistics | Open |
| MM-012 | No desktop SQLite/persistence system | Persistence | High | No implementation | `systems/`, `data/` | Restart progress not established | Reliable profile save/recovery | Implement SQLite save manager | P1 engine | Open |
| MM-013 | GUI behavior needs manual verification | QA/UI | Medium | Audit session has no shared browser/interactive verification | `interface/app.py`, web | Headless pass only | Resizing/input/audio/pause verified | Manual or desktop automation test | GUI environment | Open |
| MM-014 | No full 3.12 Windows clean setup verification | Installation | Medium | Audit environment is Python 3.15 | `setup.ps1`, `.venv` | 3.15 passes | Clean supported Windows 3.12 test | Run matrix | Windows test machine | Open |

## 11. Files requiring modification

Likely:

- `README.md`
- `data/` and campaign modules
- `engine/state.py`
- `solver/search.py`
- `generator/`
- `interface/app.py`
- `systems/`
- `web/game.js`
- `web/index.html`
- `web/firebase-config.js`
- `web/firebase-sync.js`
- `tests/`
- new backend/payment modules and secure configuration
- new docs/report updates

No source files were modified during this audit. This report is the only
requested audit artifact.

## 12. Development roadmap

### P0 – Critical blockers

- MM-002: campaign/level model and validated level format.
- MM-003: reliable save/profile foundation.
- MM-005: provider/backend decision and secure monetization architecture.
- MM-010: independent solver validator.

### P1 – Core game completion

- Harden move validation and state invariants.
- Establish solver performance/cancellation and relabel optimality.
- Add generator campaign invariants and independent replay tests.

### P2 – Campaign and levels

- Generate and validate levels; add manifest, selection, unlocking and stars.

### P3 – Profiles

- Guest/SQLite profile, statistics, records and recovery.
- Configure/test Firebase only as optional synchronization.

### P4 – Premium monetization

- Select payment provider and complete backend order/signature/webhook,
  entitlement, purchase history and refund architecture.
- Add desktop/browser checkout viewer and secure solution retrieval.

### P5 – Graphics and experience

- Expand assets, animations, sound, accessibility and responsive browser QA.

### P6 – Release preparation

- Clean Windows setup matrix, browser automation, packaging/deployment,
  documentation and final QA.

## 13. Final recommendation

Do not begin a 100-level or monetization milestone until P0/P1 is approved.
The project is a credible functional prototype, but campaign, profiles,
payment and release-critical persistence are absent. README and audit claims
must not imply otherwise.

## 14. Approval gate

Per the requested fixing policy, no source-fix milestone should begin until
explicit approval is given. The next action is for the project owner to review
this report and approve a priority group.

## 15. Stage 1 – Core Engine Reliability (2026-12-26)

### MM-008 resolution

- Original problem: `BoardState.can_move()` did not receive board geometry and
  could not independently establish whether a move belonged to the board
  movement graph.
- Root cause: occupancy/source/jumped/destination checks in `engine/state.py`
  were geometry-independent.
- Files modified: `engine/state.py`, `engine/bitboard.py`,
  `solver/search.py`, `generator/level_generator.py`, `interface/app.py`,
  `web/game.js`, `tests/test_app_shell.py`.
- Fix: move validation now requires a `BoardGeometry`, validates coordinate
  shape and board membership, requires the move to be an edge in
  `geometry.neighbors(source)`, checks source/jumped/destination occupancy,
  and rejects board states containing off-board occupancy. Applying a move
  now also requires geometry and cannot mutate the original state.
- Desktop timer: pause/resume accounting was corrected so active time resumes
  from the resume point instead of including paused time.
- Browser: `isLegalMove` and `applyMoveToSet` now enforce valid geometry,
  board membership, the prebuilt movement graph, source/middle occupancy, and
  empty destination before mutation.

### Stage 1 test results

Executed 19 tests with:

`.\.venv\Scripts\python.exe -m unittest discover -s tests -v`

Result: 19 PASS.

Additional checks:

- `python main.py --headless`: PASS.

After Stage 1B browser regression was added, the Python suite contains 20
tests; run:

- `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`: PASS.
- `node --check web/game.js`: PASS.
- `node --check web/solver-worker.js`: PASS.
- `node --check web/firebase-sync.js`: PASS.
- Browser local-server HTTP smoke test was executed previously: HTTP 200.

### Desktop and browser status

Desktop core move validation and state APIs are implemented and unit-tested.
Browser source applies the same geometric/movement graph and occupancy rules,
but browser interaction tests or a browser automation run were not available;
browser gameplay is therefore **NOT VERIFIED**.

### Remaining Stage 1 problems

- Foreground desktop window, mouse/keyboard input and resizing need manual or
  automated GUI verification.
- Browser mouse/touch/keyboard gameplay and timer behavior need browser
  interaction automation or manual verification.
- A browser test for illegal move rejection can be added if a browser test
  runner is available, but no such runner is established in this repository.

## 16. Stage 1B – Desktop and browser gameplay verification (2026-12-26)

### Browser interaction verification

Verified with the integrated Playwright browser against
`http://127.0.0.1:8765/`:

- Page loaded successfully.
- Initial JavaScript execution failed before Stage 1B repair:
  `ReferenceError: normalizeProgress is not defined`.
- Root cause: `normalizeProgress`, `saveProgress`, `cloudSaveProgress`, and
  `mergeProgress` were nested inside `safeRead` instead of being at IFrame scope.
- Fix: moved `safeRead` closing brace before progress functions in
  `web/game.js`.
- After reload, no page or console errors were observed in the interaction run.
- 33 English Classic hole buttons rendered.
- A valid move (human row 2, column 4 to row 4, column 4) was performed.
- Move count changed to 1 and marble count changed from 32 to 31.
- Undo restored the source marble and was enabled after the move.
- Restart restored 32 marbles.
- Keyboard `R` restart and button undo were exercised.
- Desktop viewport and 390×844 mobile viewport loaded without horizontal
  document overflow (`scrollWidth=388` at 390px); board width was 343px and
  remained within the viewport.

Not verified:

- Browser pause/resume: no browser pause control or pause/resume state was
  found in the inspected implementation.
- Touch interaction: Playwright touch-capable context was not established.
- Worker solver communication: solution playback is locked and worker
  communication was not triggered; hint/solver worker behavior needs separate
  verification.
- Local-storage persistence: dedicated save/reload sequence remains.
- Touch: no touch-capable Playwright context was established.
- Browser pause/resume: no pause control was found.
- Browser local-storage persistence beyond initial loading/initial error
  repair; a dedicated persistence sequence remains.
- Console error monitoring should be repeated in a fresh retained browser
  session.

### Desktop GUI verification

The Pygame desktop executable was launched through the available Computer
Use route, but no targetable Pygame window appeared and no Pygame process
was observable. Therefore desktop GUI rendering, mouse/keyboard interaction,
resizing, pause/resume, timer, undo/restart and Esc behavior remain
**NOT VERIFIED**. This is an environment automation blocker, not a successful
desktop launch.

Manual desktop checklist:

1. Run `run_game.bat` or
   `.\.venv\Scripts\python.exe main.py`.
2. Confirm the 1280×800 window opens and 33 holes render.
3. Select a marble, choose a legal destination and confirm the middle marble
   disappears.
4. Confirm move count and remaining-marble count change.
5. Attempt an invalid/diagonal/off-board move and confirm no state change.
6. Undo and restart; confirm exact state restoration.
7. Pause and resume; confirm pause freezes and resume continues elapsed time.
8. Resize the window; confirm board/content remains proportionally usable.
9. Press Esc and confirm the application closes.

### Cross-platform parity

Python and JavaScript source both use the 33-hole English Classic graph and
orthogonal 2-hole jumps. Browser and unit-test core move paths were exercised.
Full cross-platform parity is **PARTIALLY VERIFIED**; desktop GUI parity and
browser invalid/touch/persistence/worker cases remain unverified.

### Stage 1B test commands

- Browser: integrated Playwright page load and interaction scripts.
- Browser syntax:
  `node --check web/game.js`
- Python:
  `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Desktop headless:
  `.\.venv\Scripts\python.exe main.py --headless`

### Stage 1B remaining blockers

- No verified Pygame foreground window/desktop automation target.
- Browser pause/resume is absent or needs to be confirmed in requirements
  versus implementation.
- Touch, persistence, worker communication and console monitoring need a
  dedicated browser test pass.

## 17. Stage 2 – Solver reliability and independent validation (2026-12-26)

### Solver implementation

- `solver/search.py` performs memoized DFS over occupancy tuples.
- States are represented by sorted `(row, column)` tuples for memoization;
  `BoardState` stores immutable frozensets.
- Target-aware search accepts a target and only succeeds if the sole marble
  reaches that coordinate.
- The existing compatibility wrappers return a solution only for a completed
  bounded search.
- The solver finds a feasible line; it does not establish minimum length or
  solution uniqueness. `optimality_established` is always false.

### Problems discovered and fixes

- Search limits were implicit or absent in the Python solver and did not
  expose structured completion/error metrics.
- Memoized/lru DFS could silently be used as though it were a general reliable
  API and no cancellation/node/time-budget API existed.
- No independent replay validator existed.
- Fix: added `solver.search.search(...)` bounded DFS with timeout,
  node-budget, cancellation, memo-hit/explored/failed/duration metrics and
  explicit limit status.
- Fix: added `solver.solution_validator.validate_solution(...)` to replay
  proposed moves with official geometry/rules and report detailed errors.
- Existing `find_solution` and `find_solution_to_target` remain compatibility
  wrappers.

### Tests and commands

Executed:

- `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Historic Stage 2 snapshot: 26 tests passed; later Stage 2.1 snapshot: 29
  passed; latest Stage 2.2: 32 passed.
- `.\.venv\Scripts\python.exe main.py --headless`
- `node --check web/game.js`
- `node --check web/solver-worker.js`
- `node --check web/firebase-sync.js`
- `.\.venv\Scripts\python.exe -m tools.benchmark_solver`

Added tests cover independent accepted/rejected solutions, impossible
positions, cancellation, timeout, node-budget exhaustion, target-aware replay,
and generated-state replay.

### Benchmark results (actual)

Measured on the current Windows/Python environment:

| Position | Solution | Completed | Explored | Memo hits | Failed | Duration |
|---|---|---|---:|---:|---:|---:|
| Center empty | Yes | Yes | 10,845 | 19,940 | 10,813 | 0.668739 s |
| Center empty target `(3,3)` | Yes | Yes | 10,846 | 19,940 | 10,814 | 0.706369 s |
| Impossible `(0,2),(6,4)` | No | Yes | 1 | 0 | 1 | 0.000015 s |

These are one-run observations from `tools/benchmark_solver.py`, not
guaranteed or representative worst-case timings.

### Remaining solver limitations

- Minimum-move and uniqueness guarantees are not implemented/proven.
- `SearchMetrics.failed_states` is not identical to all terminal failed
  states in memoized subtrees and should be interpreted with the memo-hit
  metric.
- Browser worker output was syntax-checked but not independently compared
  with Python solver output in an automated cross-platform test.
- Search API should be reviewed for recursion depth and high-board performance.
- The independent validator's detailed replay count is measured successes;
  malformed/illegal moves report partial replay counts.

### Stage 2 status

MM-007 is partially addressed: the audit now distinguishes feasible search
from optimality/uniqueness instead of implying guarantees. It remains open
until a mathematically established minimum/unique algorithm and tests exist.

Updated equal-domain estimate: solver improved from 2/4 to 3/4. Using the
same equal-domain method, overall is approximately **21/44 = 47.7%**,
not 80% or 100%.

### Files modified in Stage 2

- `solver/search.py`
- `solver/solution_validator.py`
- `tests/test_app_shell.py`
- `tools/benchmark_solver.py`
- `MARBLE_MASTERS_DEVELOPMENT_AUDIT.md`

## 18. Stage 2.1 – Final solver QA and campaign-readiness review (2026-12-26)

### Validator review

`solver/solution_validator.py` independently replays proposed moves and does
not trust search success flags or internal solver state. It uses the official
`BoardGeometry.neighbors`, `legal_moves`, and `BoardState.apply_move`
implementations. This is genuinely independent replay, but it shares critical
move-validation and state-transition code with the solver. Sharing official
rules is desirable for consistency and may hide a common rules bug; this
cannot be called fully independent implementation validation until
cross-platform/fixture tests compare another implementation.

The validator rejects malformed/non-sequence solution input and now safely
handles `None`, strings, bytes and non-tuple/list containers. Empty or
incomplete sequences are checked by final marble count/target. Coordinate,
board membership, graph-edge, occupancy and count-reduction checks are present.

### Search API review

Timeout, cancellation and node-budget interruption set `limit_reached`,
`completed=False`, and do not return as completed no-solution searches.
Memoized DFS is correct for a single feasible-line search within a given
bounds. `failed_states` is a DFS failure count and may undercount terminal
states reached via memo hits; it should not be interpreted as exhaustive
failed-state population. Recursion depth is bounded approximately by 32
marbles, low risk for English Classic. Python memory scales with memoization
and could be significant for alternate/higher states.

### Browser worker parity

The worker uses equivalent orthogonal/mask/DFS concepts for untargeted
English Classic search. It is not target-aware: it terminates successfully
at any one remaining marble and does not consume a target position. It does
not expose structured timeout/cancellation/node completion semantics like the
Python API; fixed limits are reported as a generic error.

Automated fixed-position Python/JavaScript worker parity was added.
The center-empty 32-marble position returned a worker solution and Python
returned a solution; worker move count reduced marble count to one. Exact move
sequences and worker final-state replay are not yet asserted. Target-aware
browser/Python parity is not established.

### Stage 2.1 expanded benchmark

The benchmark is now traced-memory-instrumented. Results below are actual
single runs with `tracemalloc`, not worst-case results:

| Position | Solution | Completed | Explored | Memo hits | Failed | Runtime | Peak traced bytes |
|---|---|---|---:|---:|---:|---:|---:|
| Center empty | Yes | Yes | 10,845 | 19,940 | 10,813 | 3.450049 s | 2,327,904 |
| Center empty target `(3,3)` | Yes | Yes | 10,846 | 19,940 | 10,814 | 3.407937 s | 2,299,168 |
| One marble `(3,3)` | Yes | Yes | 1 | 0 | 0 | 0.000023 s | 1,816 |
| Impossible `(0,2),(6,4)` | No | Yes | 1 | 0 | 1 | 0.000052 s | 2,400 |
| Low-marble edge | No | Yes | 5 | 0 | 5 | 0.000456 s | 3,152 |

Environment: Windows, Python 3.15.2, Pygame environment, CPython.
`tracemalloc` materially affects timing; compare to prior
non-traced benchmarks cautiously.

### Stage 2.1 tests

Executed:

- `.\.venv\Scripts\python.exe -m unittest discover -s tests -v`
- Result: 29 passed, 0 failed.
- `.\.venv\Scripts\python.exe -m tools.benchmark_solver`
- `.\.venv\Scripts\python.exe main.py --headless`
- `node --check web/game.js`
- `node --check web/solver-worker.js`
- `node --check web/firebase-sync.js`

### Campaign readiness checklist

1. Can the solver find valid solutions? **YES**, for tested representative
   positions; no claim across all campaign shapes or positions.
2. Can the validator independently confirm them? **PARTIALLY**: replay and
   official-rule checks exist, but shared critical rules limit independent
   implementation assurance.
3. Can generated positions be validated? **PARTIALLY**: tests replay
   generated positions, but no 100-level campaign pipeline exists.
4. Can the system reject unsolvable positions? **YES** for completed searches
   in tested cases; only bounded completed searches establish no-solution.
5. Can search be safely interrupted? **YES** for Python timeout/cancellation/
   node limits in tests; Python process/thread safety should be considered for
   UI integration.
6. Is the solver reliable enough for 100 campaign levels? **NOT YET**:
   target/worker parity gaps, shared-rule validation, insufficient alternate-
   shape/higher-complexity evidence and no campaign validator pipeline.

Overall Stage 2.1 recommendation: do not begin campaign development until
target-aware worker parity and independent rule fixtures/pipelines are
approved and completed.

## 19. Stage 2.2 – Solver parity, reference fixtures and final reliability (2026-12-26)

### Implemented

- `web/solver-worker.js` now supports untargeted and target-aware searches,
  target verification, timeout/node/ cancellation input, explored/memo/failed
  metrics, and explicit completed/interrupted status.
- Worker `cancel` command support is present, but actual browser cancellation
  remains most reliable through `terminate()` because a synchronous worker
  search cannot process a queued event-loop cancel message until it yields.
- Fixed Python/JavaScript center-empty untargeted and target-aware parity tests
  replay worker solutions and verify the center final state.
- Small reference movement fixtures in
  `tests/fixtures/movement_rules.json` and
  `tools/reference_movement_rules.js` compare production Python behavior
  against manually defined expected rules.

### Actual test results

- Python suite: 32 passed, 0 failed.
- JavaScript syntax:
  - `node --check web/solver-worker.js`: PASS.
  - `node --check web/game.js`: PASS.
- Desktop headless: PASS.
- Automated worker harness: PASS for fixed untargeted and target-aware
  center-empty positions.
- Browser interaction remains not established for the worker target protocol;
  Playwright Worker integration was not used in this milestone.

### Remaining limitations

- Browser target-aware center search needs a substantially higher node budget
  than Python in this implementation and may exceed the worker's normal limits.
- Worker cancellation via in-worker command cannot safely interrupt synchronous
  DFS from the event loop; terminate remains the practical browser cleanup.
- Exact worker/Python move sequences are not expected to match.
- Optimality and uniqueness remain unproved.

### Campaign readiness Stage 2.2

Solver/validator/worker target-aware fixtures are substantially improved.
Campaign 100-level generation is still not ready for automatic progression:
target-aware worker runtime should be bounded for normal browser use and
campaign-scale independent validation remains to be built.

## 20. Stage 2.3 – Final worker QA and campaign-readiness gate

### Worker lifecycle and browser integration

`web/game.js` now creates worker requests through a request-generation guard,
ignores stale responses, terminates the active worker on timeout/error,
clears request state and can issue future requests after failure. Restart
termination rejects pending work and invalidates the generation. Cooperative
worker `cancel` messages remain unreliable while DFS executes synchronously;
this implementation documents `worker.terminate()` as the reliable cancellation
mechanism.

A shared browser server and Playwright session loaded the page and executed a
Hint request. The browser worker returned a hint
(`row 4, column 2 -> row 4, column 4`) and loading resolved normally.

### Worker benchmark table (one run)

Default browser budget for the harness: 900,000 nodes / 12 seconds, unless a
fixture explicitly sets a smaller node budget.

| ID | Marbles | Target | Solution | Completed | Explored | Memo hits | Failed | Runtime | Limit |
|---|---:|---|---|---|---:|---:|---:|---:|---|
| center-empty | 32 | none | yes | yes | 6,555 | 10,382 | 6,524 | 0.0254 s | none |
| center-target | 32 | 24 | no | no | 900,000 | 3,018,205 | 899,977 | 3.9915 s | node_limit |
| one-marble | 1 | none | yes | yes | 0 | 0 | 0 | 0.00020 s | none |
| impossible-pair | 2 | none | no | yes | 1 | 0 | 1 | 0.00015 s | none |
| generated-4 | 4 | 24 | yes | yes | 4 | 0 | 1 | 0.00049 s | none |
| generated-8 | 8 | 24 | yes | yes | 15 | 0 | 8 | 0.00051 s | none |
| generated-12 | 12 | 24 | yes | yes | 583 | 564 | 572 | 0.0060 s | none |
| limited-low-budget | 32 | 24 | no | no | 1,000 | 1,278 | 976 | 0.0051 s | node_limit |

These are VM harness observations, not worst-case claims.

### Independent movement fixtures

Reference fixtures passed for horizontal, vertical, diagonal, invalid
distance, off-board, missing occupancy, occupied destination and invalid
coordinate-format cases. Expanded supported-geometry fixtures passed:
mini cross, diamond, triangle and fortress examples, in addition to English
Classic.

### Campaign validator

`tools/campaign_validator.py` validates IDs/seeds, geometry, starting
positions, targets, duplicate starts, solver interruption/no-solution,
supplied/independent replay and final counts. CLI and unit tests executed.
The deliberately mixed test fixture correctly returned invalid for the
off-board target; no campaign manifest or 100 levels were invented.

### Stage 2.3 commands/results

- `python -m unittest discover -s tests -v`: 34 passed.
- `python main.py --headless`: PASS.
- `node --check web/solver-worker.js`: PASS.
- `node --check web/game.js`: PASS.
- `node tools/reference_movement_rules.js tests/fixtures/movement_rules.json`: PASS.
- `node tools/worker_benchmark.js`: actual table above.
- Python benchmark: center 10,845 explored / 4.910871 s with tracemalloc;
  target 10,846 / 4.915286 s; other cases reported.
- Campaign validator: fixture run correctly returned `INVALID` due to
  `level[1]: invalid target`.
- Browser hint lifecycle: Playwright verified worker result and loading resolved.

### Stage 2.3 remaining blockers

- Center target-aware worker hits the default 900,000-node limit and needs
  substantially more nodes; normal budget remains accepted explicitly rather
  than silently raised.
- Full browser worker timeout/cancellation stress and stale-result races need
  dedicated browser automation.
- Campaign-scale validator performance and manifest schema remain to be
  designed in a later approved milestone.
- Optimality and uniqueness remain unproved.
