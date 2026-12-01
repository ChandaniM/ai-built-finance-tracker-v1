# Test report: Sprint 7 (T-055, T-056, T-057, T-058, T-059)

Date 2026-12-02. Tester S7. Running app at http://localhost:8000 (image contains `apps/privacy/deletion.py::delete_account`, i.e. includes commit 969a0c9; no rebuild needed). Developer report docs/reports/2026-12-01-dev-D.md treated as a claim only.

Scripts (re-runnable): `docs/qa/sprint7-screens/live.js` (seed + slip delete + delete-all in Chromium at 1280 and 390, counts via `count.py`, audit via `audit.py`), `live2.js` (declined consent, IDOR, CSRF, admin). Run: `NODE_PATH=.tools/node_modules PUPPETEER_CACHE_DIR=.tools/browsers node docs/qa/sprint7-screens/live.js`. Screens in `docs/qa/sprint7-screens/*.png`.

## Verdicts
| Task | Verdict |
|---|---|
| T-055 Audit log | Verified (by tester) |
| T-056 Delete one slip | Verified (by tester) |
| T-057 Delete all my data | Verified (by tester) |
| T-058 Delete account | Verified (by tester) |
| T-059 Admin off, admin views logged | Verified (by tester) |

## Criteria and evidence
| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Tests re-run by me | Pass | `docker compose run --rm -e DB_NAME=qa_s7 test`: `589 passed` (full suite at start). Re-run of privacy + live + log-redaction subset after worktree changed: `44 passed`. |
| 2 | Slip delete (LIVE, 1280): file and row gone | Pass | Before: my media files = imports/...csv + slips/...pdf, `documents_document` 1. After clicking "Delete slip": `documents_document` row absent from count, my files 1 (import only), flash "Your salary slip has been deleted.", slip rows 0. |
| 3 | Slip audit row holds id only | Pass | `AUDIT {action: slip_delete, object_type: Document, object_id: 741b5300-... (uuid), actor_id: None, ip_hash: <64 hex>}`. No name, amount, file name. |
| 4 | Delete-all via UI dialog (1280 and 390): dialog matches screen 24 | Pass | Dialog open, focus lands in input, 520px wide at 1280, 358px at 390, no horizontal overflow; heading "Delete everything?", list, "Type DELETE to confirm", "Delete all my data" / "Keep my data". Screens `w1280-02-dialog.png`, `w390-02-dialog.png`. |
| 5 | Wrong word and empty input delete nothing | Pass | "delete" and "" both -> 400 with "Type DELETE exactly, in capitals."; the user and data still existed afterwards (the correct word was then accepted and deleted everything; I did not take a separate DB count between the wrong-word step and the final step). Screen `w1280-03-wrong-word.png`. |
| 6 | Verified-deletion screen matches screen 25 | Pass | "Your data has been deleted", "Deletion verified at 06:39 p.m. Records found: 0. Files found: 0. Your login no longer works." + 14-day backup note, "Start fresh". Screens `*-04-deleted.png`. |
| 7 | Zero rows in ALL tables and zero files | Pass | `count.py` scans all 22 public tables by user_id/owner_id and by text match of email and expense-note marker. Before: 20 rows. After delete-all: `USER_ROW_EXISTS False`, `MEDIA_FILES MY FILES LEFT []` at both widths (media 95 -> 93 at 1280 incl. slip deleted earlier; 96 -> 94 at 390 where slip + staged upload both existed). `TOTAL_ROWS_LEFT 1` = `axes_accessattempt` created by MY post-deletion login attempt with the deleted email (see Notes), not left over from the user. |
| 8 | Session ended, login fails | Pass | Old session cookie replayed in fresh browser: /account/ and /expenses/ -> `/accounts/login/?next=...`. Login with the deleted credentials -> "Email or password is incorrect." (The `LIVE_SESSIONS 31` printed after deletion is a script artefact: with the user gone it counts anonymous sessions whose user id is None; it is not evidence either way. Session removal is evidenced by the cookie replay above and `test_all_sessions_of_the_user_end_other_users_keep_theirs`.) |
| 9 | Receipt can't be forged | Pass | `?r=forged` -> login page. Valid signed receipt reopens (by design, 15 min, shows only counts and time). |
| 10 | Declined-consent user can delete account, sees no data | Pass | Signup, "No thanks" -> declined page with "Delete this account" link. /expenses/, /dashboard/, /imports/, /account/ all redirect to /consent/. Delete page has no user data (no names, no amounts). Delete works: `C user exists? False`. Screens `c-01..c-03-*-390.png`. |
| 11 | Audit rows: no amounts, file names, raw IPs | Pass | All printed AUDIT rows: only action, uuid/int ids, timestamp, 64-char keyed hash. Model has no free-text field (test_audit passes). Audit rows survive deletion (user 705: 5 rows after account delete). |
| 12 | Admin off | Pass | Anonymous and staff+superuser: `/admin/`, `/admin/login/`, `/support/users/<id>/`, `/account/support/users/<id>/` -> 404. Running app: `PRIVACY_SUPPORT_VIEW_ENABLED <unset>`, `django.contrib.admin` not installed. `admin_view` audit rows: 0. |
| 13 | With flag set, admin view is logged before data shown | Pass (unit + code) | Flag cannot be set in the running app (not env driven), so tested in test client: `tests/unit/privacy/test_support_access.py` 5 passed, including "missing user is still logged then 404". `support.py` calls `audit.record(ADMIN_VIEW)` before the lookup count and `render`. Page shows counts only. Not run live (flag unset). |
| 14 | IDOR | Pass | B (valid CSRF) POST delete A's slip id -> 404; B GET A's slip download -> 404; A's slip and profile intact. B POST delete-all with smuggled `user_id`, `user`, `id` -> only B deleted; A intact (`A_SLIPS 1`, profile "Victim Vee"). |
| 15 | CSRF required | Pass | slip delete with no token 403, bad token 403, delete-all `confirm=DELETE` without token 403; GET slip-delete 405; GET delete-all only renders the page. A intact afterwards. Anonymous -> redirect to sign-in for /account/, delete-all, slip delete. |
| 16 | S6 registration hook and failing guard | Pass | `register()` in `apps/privacy/deletion.py`, docstring explains; `investments.Holding` registers in `apps/investments/apps.py` (now in worktree; running app predates it, so Holding not exercised live). Guard `test_every_user_owned_model_is_registered` passes; I ran the same logic in the app with `profiles.Consent` removed from the registry: `['profiles.Consent']` is reported (so it would fail). |
| 17 | Sensitive data in logs | Pass | `docker compose logs app`: 0 matches for my test emails, marker, names. Only `log.error` in privacy views logs user pk. |
| 18 | ruff | Pass | `.venv/bin/ruff check src tests` -> `All checks passed!`. |

## Bugs / observations (none block verification)
| # | Severity | Description |
|---|---|---|
| 1 | Low (a11y) | The delete-all confirm page (`/account/delete-all/`, also used by declined users) has no `h1`, only an `h2` "Delete everything?" (`h1 count 0`). Screen readers/heading navigation lose the page title. Fix: render as h1 on the standalone page. |
| 2 | Low | Guard test only detects a FK field literally named `user`. A future model with `owner`/`created_by` FK to User would not trip it. Holdings use `user`, so fine today. |
| 3 | Low (privacy) | django-axes stores email + IP for any login attempt, including attempts for an already-deleted account. Deletion purges existing records, but a later attempt re-creates one (seen: my own login attempt). Covered by axes' normal cooloff; confirm retention in S8. |
| 4 | Info | `client_ip` uses `REMOTE_ADDR`; behind a proxy all events hash the same address. Needs `X-Forwarded-For` handling at deploy (DevOps). |
| 5 | Info | `ruff format --check` flags `src/apps/ledger/models.py` (not an S7 file, not in the task's required checks). |

## Not tested
- Admin view with the flag ON against the running app (flag is not env configurable; covered by test client only).
- Holdings deletion live (running app image predates the investments app; unit/guard only).
- Backup removal within 14 days (infrastructure, not testable locally).
- Concurrent delete-all, deletion failure injection live (unit tests `test_verification_failure_keeps_account_and_says_so`, `test_rows_left_behind_abort_and_roll_back` pass).
- Screen-reader and axe pass (planned T-061).

## Incidents
None. Developer claims matched what I observed.
