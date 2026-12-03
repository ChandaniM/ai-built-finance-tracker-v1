# Test report: Sprint 6 and Sprint 8 (functional)

Date 2026-12-02/03. Tester S6/S8. Running app http://localhost:8000 (container not rebuilt by me; it contains csp.py and the new sign-up flow). Visual verdicts: **pending restyle** (Developer H is restyling all templates; a later visual pass covers it). Scripts (re-runnable, Puppeteer): `.tools/qa/s68-a.js` (sip|stock flows), `s68-b.js` (T-108, CSP), `s68-c.js` (T-109), `s68lib.js`. Raw output: `.tools/qa/stock.out`, `b.out`, `c.out`, `s68-full.txt`.

## Verdicts
| Task | Status set | Note |
|---|---|---|
| T-042, T-043, T-045, T-046, T-048, T-111, T-051, T-114, T-112, T-113 | Verified (by tester) | functional only; visual pending restyle |
| T-044 | In progress | bug S6-1 (Medium) |
| T-108, T-109, T-110 | Verified (by tester) | functional; Low notes below |
| T-063 | Verified (by tester) | perf script re-run by me |
| T-117 | In progress | S2-6 (390 px chip) is visual, pending restyle; S6-3 false lint claim |

## Evidence
| Check | Result | Evidence |
|---|---|---|
| Full suite | Pass | `docker compose run --rm -e DB_NAME=qa_s68 test`: `684 passed, 1 skipped` (skip = empty PLACEHOLDER parametrize) |
| ruff format | Pass | `.venv/bin/ruff format --check .`: `182 files already formatted` |
| ruff check | **Fail** | `.venv/bin/ruff check .`: `Found 2 errors`: `src/apps/core/views.py:62:101 E501`, `:63:101 E501` (file last committed in 5de0e3f, untouched by G) |
| SIP CSV live (new user, onboarding skipped) | Pass | /investments/ and dashboard: Invested 40,000.00, Value 42,500.00, GAIN +2,500.00 +6.25%; rows +1,500.00 +15.00% and -1,000.00 -10.00% |
| Stock CSV live | Pass | 19,641.50 / 19,251.75, LOSS -389.75 -1.98%; FAKEC +460.25 +5.33% |
| SIP and stock XLSX | Pass | same totals, 3 rows after xlsx import |
| Snapshot rule: same-date re-import | Pass | still 3 rows (replaced, not doubled) |
| Snapshot rule: older date skipped | Pass for data, **Fail for message** | data unchanged (as of 03/12/2026) but flash says "Imported 3 holdings." (S6-1) |
| Zero invested | Pass | FAKEZ: invested 0.00, GAIN +250.00, % shows `n/a`; total -139.75 -0.71%, no crash |
| Empty state | Pass | dashboard "Nothing to show yet" with import guidance; /investments/ "No investments yet" and no zero figures |
| Glyph plus word | Pass | "▲ GAIN" / "▼ LOSS" (word is Gain not Profit; decisions.md 2026-12-02 logs it) |
| All time toggle | Partly | link `?scope=all` present and shows all-time; month scope view not driven live (unit tests cover it, pass) |
| Holdings on /investments/ | Pass | SIP and stock tables with totals |
| Delete-all removes holdings | Pass | after each run: shell count `holdings total 0 orphans 0 qa-s68 users left 0` |
| T-108 neutral | Pass | new email and registered email: same URL and byte-identical page text; no "already exists" |
| T-108 limits | Pass (per-email), per-IP not live | per-email: 3rd attempt on one email in an hour gives 429 (`[1,200],[2,200],[3,429],[4,429],[5,429]` for registered re-signups after the initial sign-up). Per-IP 5/hour not testable live: dev setting is 200; covered by unit tests only |
| T-109 | Pass | 24 failed logins on 24 different emails: `[400 x19, 429 x5]` (20th failure trips the limit) |
| T-110 header | Pass | 16 document responses (login, signup, reset, 404, dashboard, investments, imports, template, expenses, account, step 1, pdf): all carry CSP: `default-src 'self'; script-src 'self'; style-src 'self'; style-src-attr 'unsafe-inline'; ...; frame-ancestors 'none'` |
| T-110 no inline scripts | Pass | 0 inline `<script>` and 0 `on*` attributes on dashboard, investments, imports, account, login |
| T-110 console | Pass with note | No CSP violations on dashboard, investments, imports, expenses, account, onboarding, login, signup. One violation on the 404 page (Django DEBUG technical 404 uses a `<style>` element); dev-only (S6-2, Low) |
| T-117 greeting IST | Pass | live "Good morning, QA" at 08:26 IST; unit test covers 02:53 UTC = 08:23 IST (in suite) |
| T-117 slip chip 390 px, S2-6 | Not tested | visual, pending restyle |
| T-063 | Pass | `docker compose exec -T app sh -c 'cd /app/src && python -' < scripts/perf_check.py`: seeded 5000; 13 queries; dashboard median 11 ms; CSV 1,000 rows parsed=1000 errors=0 median 11 ms; cleanup user deleted=True |

## Bugs
| ID | Sev | Task | Steps | Expected | Actual |
|---|---|---|---|---|---|
| S6-1 | Medium | T-044 | Import a SIP or stock file, then confirm a second file with As-of date 01/01/2020 | Message says nothing was imported (older than current snapshot) | Flash "Imported 3 holdings. The original file has been deleted." although nothing changed (developer admitted skip count is not shown) |
| S6-2 | Low | T-110 | Open any unknown URL in dev (DEBUG) | no CSP console error | CSP violation from Django's debug 404 style block. Dev only; confirm the production 404 once DEBUG is off |
| S6-3 | Low | T-117 | `.venv/bin/ruff check .` | All checks passed (claimed by Developer G) | 2 E501 errors in core/views.py |
| S6-4 | Low | T-044 | n/a | plan title says "mapping" | no mapping screen for SIP/stock (decisions.md 2026-12-02 records it; Owner to confirm) |
| S6-5 | Info | T-063 | Read the script | n/a | timing is in-process, not HTTP; script deletes its user by ORM, not by the app's delete-all (it seeds no files) |

## Not tested
- Visual and responsive checks (all templates): pending restyle.
- Month-scope investments view live; dashboard with ledger data plus holdings combined live.
- Per-IP sign-up limit live (dev limit 200); TRUSTED_PROXY_COUNT behaviour.
- Real broker statements. Keyboard and screen reader pass of holdings_preview.
- After the T-109 test my IP is throttled for the axes window (about 15 minutes); no throwaway users remain.

## Incidents
Logged in docs/incidents.md: Developer G claimed `ruff check .` passes; it reports 2 errors.
