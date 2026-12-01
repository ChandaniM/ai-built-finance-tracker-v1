# Test report: Sprint 3 Track A (tester 1), 2026-12-01, commit 8a39a15

Verdicts: T-115 Verified. T-028 Verified. T-029 In progress (bug A-1). T-030 In progress (bugs A-2, A-3). T-031 Verified. Shared fixes (8a39a15): pass, with one stale comment (A-4) and a pre-existing format finding.

## Evidence
| Check | Result |
|---|---|
| `docker compose run --rm test` | 430 passed, 206 warnings (re-run by tester) |
| ruff check (`python -m ruff check --no-cache .` in test container) | All checks passed |
| ruff format --check | 1 file would be reformatted: `tests/unit/test_onboarding_fixes.py` (single quotes; last touched in 43e4c5c, before Sprint 3). Not a Sprint 3 regression |
| Nav test (real pages) | tests/unit/test_nav_sections.py passes; it asserts the expenses list markers and the upload page markers, and every sidebar/tab link returns 200 and is not "#" |
| Live add 250 (US-3) | Row "QAZNOTE-tea-250 / 01/12/2026 / Food / ₹250", total ₹250, flash "Expense added." |
| Live edit | 250 changed to 275, note changed; list shows ₹275 |
| Live delete | GET delete page shows confirmation and deletes nothing (3 rows still listed); "Keep it" keeps it; POST without CSRF gives 403; real POST deletes, total drops, list updated; second delete gives 404 |
| Indian grouping | ₹1,23,456.78 and ₹99,99,99,99,999.99; total ₹1,00,00,01,23,706.77. Input "₹1,23,456.78" accepted |
| Rejected amounts | 0, -5, 1e3, empty: "Amount must be a number above zero."; 1.234: "at most 2 decimal places"; 1000000000000: "too large" (all HTTP 400) |
| Validation a11y | Date 31/02/2026, amount "abc", 201-char note: summary callout focused (id errsum); each invalid field has aria-invalid=true and aria-describedby pointing at existing ids (hint + error id) |
| XSS | Note `<script>window.__x=1</script>` rendered as text; window.__x undefined |
| User isolation | User B: GET edit 404, GET delete 404, POST delete 404, POST edit 404, own list empty. Anonymous: redirect to login. Malformed id: 404 |
| 413 page | POST 10.2 MB to /onboarding/step-1/ passes the size check (403 CSRF, no token sent); 10.6 MB and 11 MB give 413 "That file is too large ... at most 10 MB. Nothing was saved." Screens a-09-413-1280/390.png |
| Log privacy (T-031, NFR Privacy) | `docker compose logs app` (107 lines) grepped for QAZNOTE, 123456, 1,23,456, 99999999, 99,99,99, tea-250, 275, edited, hack, the test password, sessionid, csrftoken: 0 matches each. Logs contain only "Bad Request: /expenses/" style path lines. Filter behaviour also covered by passing unit tests (tests/unit/ledger/test_log_hygiene.py, tests/unit/test_log_redaction.py) |
| Keyboard order (1280) | Skip/brand, sidebar items, sign out, collapse, "Send a new link", Previous month, date, amount, category, note, Add expense; 3px solid focus ring on every stop. At 390: brand, resend, month nav, form, then tab bar |

## Prototype comparison (screens 21, 22), screens in docs/qa/sprint3-screens/A/
Layout matches: heading, month nav, list card with total, Add card, error summary plus inline errors with icon. Differences:
- Delete links are navy, prototype shows red text (A-2).
- Category names differ from the prototype sample (Food vs "Food & dining"); this is the Owner-accepted default list AP-8, so not a bug.
- Prototype validation screen has no summary callout; the build adds one (an accessibility gain, accepted).
- Note input has maxlength=400 while the server limit is 200 (A-5, low).

## Bugs
| ID | Sev | Task | Steps | Expected | Actual |
|---|---|---|---|---|---|
| A-1 | High | T-029 | Create a user, add an expense, then `User.objects.filter(...).delete()` | User and their data deleted (FR-18 / FR-22, T-056, T-057 depend on this) | `ProtectedError: Cannot delete ... protected foreign keys: 'Category.user'`. Transaction.category is PROTECT, and cascading from User hits it. Any user who has an expense cannot be deleted. I had to delete the transactions first |
| A-2 | Medium | T-030 | Open /expenses/ with a row; inspect Delete link | Red text as prototype (--c-loss) | Computed colour rgb(31,58,95) (navy). `.btn.ghost` (2 classes) overrides `.danger-t` (1 class) in ledger.css |
| A-3 | Medium | T-030 | At 390 px add ₹99,99,99,99,999.99; view /expenses/ | No horizontal scroll (design requires large-number state) | scrollWidth 400 > 390: both cards are 400 px wide, page scrolls sideways |
| A-4 | Low | T-115 | Read base.py LOGGING | Comment accurate | Still says "PLACEHOLDER ... passes every record through unchanged", but T-031 filled it. File is frozen, report to CEO |
| A-5 | Low | T-030 | Note input maxlength=400 | Matches 200 server limit | Users can type 400 and then get an error |

## Not tested
- Prototype screen 21/22 phone comparison was viewed only through the 390 live screenshots, not pixel-compared.
- Contrast ratios of the ledger CSS were not computed this sprint.
- Month navigation to past months and the dd/mm/yyyy edge cases beyond 31/02 were covered only by the developer unit tests (passing), not live.
- Performance, screen-reader run: not tested.

## Incidents
None logged. Dev claims matched what I re-ran (430 tests pass). A-1 is a defect, not a false claim.

Throwaway users (5, prefix qa-a) and their transactions were deleted; count afterwards 0.
