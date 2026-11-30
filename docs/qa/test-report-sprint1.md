# Test report: Sprint 1 part 1 (T-013, T-014, T-015, T-016)
Date 2026-11-30. Tester re-ran everything; developer evidence not used. Scope: local only, HTTP checks via `docker compose exec app python` (no curl, no browser). T-017 to T-020 not verified.

## Re-runs
| Check | Result |
|---|---|
| `docker compose run --rm test` (Postgres 17, Python 3.13) | `73 passed, 37 warnings in 4.27s` (matches claim; warnings are WhiteNoise "No directory at staticfiles") |
| `.venv/bin/ruff check .` / `ruff format --check .` | `All checks passed!` / `49 files already formatted` |
| Host `pytest` (69 passed, 4 skipped claim) | not re-run (container run covers it, includes the 4 live tests) |

## T-013 custom user, hashing, auth settings: Pass
| Criterion | Evidence |
|---|---|
| Email is login, case-insensitive unique | `USERNAME_FIELD="email"`, `UniqueConstraint(Lower("email"))`; live: upper-case duplicate rejected; upper-case login variant hit same lockout |
| Argon2 | DB hash `argon2$argon2id$v=19$m=102400,t=2,p=8$...` (len 112); 12 argon2 users, 0 pbkdf2; raw password not in hash |
| Min length 12 | live POST "short1" -> 400, "Password needs at least 12 characters. You have 6." |
| Common-password / numeric / similarity validators | live: "password1234", "123456789012", "<email-local>example" all -> 400 with aria-invalid |

## T-014 sign-up: Pass
| Criterion | Evidence |
|---|---|
| Field errors tied by aria-describedby | HTML: `<input id="email" aria-invalid="true" aria-describedby="email-e">` and `<div class="err" id="email-e">`; password: `aria-describedby="password-h password-e"` |
| CSRF | hidden `csrfmiddlewaretoken` present; POST without token -> 403 |
| Valid sign-up | 302 to `/`, user logged in, verification mail sent |
| Validation (bad email, weak pw) | 400 with messages above |

## T-015 email verification: Pass
| Criterion | Evidence |
|---|---|
| Mail delivered (mailpit) | live sign-up, mailpit search `to:<email>` -> 1 message with link |
| Single use | link opened -> 200, again -> 410 |
| Expiry | tester aged token: `expires_at = now-1s` -> `consume` returns None; token with 30 s left -> verified, second use None. Lifetime = 24.0 h |
| Token stored hashed | `token_hash` only (SHA-256); raw lookup finds nothing |
| Reissue invalidates old link | old token -> None |
| Resend throttle | resend within 60 s -> 302 with warning (tested via status only, message text not read) |
| Unknown token | `/accounts/verify/bogus/` -> 410 |

## T-016 login/logout/throttle: Pass
| Criterion | Evidence |
|---|---|
| Generic error | wrong password for real account and unknown email -> identical text "Email or password is incorrect. Check them and try again." (both 400) |
| Throttle | failures 1-4 -> 400, 5th and later -> 429 "Too many sign-in attempts. Wait 15 minutes..."; correct password while locked -> 429; upper-case email variant -> 429; `X-Forwarded-For` spoof -> still 429; other account unaffected (302); unknown email locks identically (no existence leak) |
| Lockout clears | tester aged the AccessAttempt row 16 min; correct password then -> 302 `/`. Cooloff 15 min as documented |
| Logout | GET -> 405; POST -> 302 `/accounts/login/` |
| Open redirect | `next=http://evil.example/` -> redirected to `/` |
| Cookies | session HttpOnly/SameSite=Lax set in settings; CSRF cookie observed `SameSite=Lax` (dev, not Secure; prod Secure setting seen in settings only, not run) |

## Account enumeration
| Vector | Result |
|---|---|
| Login | not enumerable (same error, same lockout text/status) |
| Verify | not enumerable (all bad tokens 410) |
| Sign-up | ENUMERABLE: existing email (any case) -> field error "An account with this email already exists. Sign in instead."; no throttle on sign-up, so a list of emails can be tested at will |

## Bugs / findings (none block the task rows)
| ID | Severity | Finding |
|---|---|---|
| S1-1 | Medium | Sign-up reveals registered emails and is unthrottled (bulk harvesting). FR-20 and arch s.6 do not require non-enumeration, and the developer logged it in decisions.md, so it does not fail T-014. For a personal-finance app I rate Medium; fix: "check your email" flow or throttle sign-up per IP. Needs Owner/BA decision. |
| S1-2 | Medium | Throttle key is (IP + email). One IP can try one password against unlimited different emails (spraying) and a botnet can rotate IPs; no per-IP or per-account global limit. Meets "locks after 5 failures" as written. Also behind a proxy, trusted-proxy config is needed (developer admits). |
| S1-3 | Low | Sign-up can trigger verification mail to any address; no per-IP limit (spam relay vector). |
| S1-4 | Low | Unverified users are not restricted; arch s.6 lists email verification as a takeover control but nothing enforces it yet. Confirm intended scope with T-019/T-020. |

## Not tested
Visual match to design/PNGs and show/hide password JS (no browser); screen reader and keyboard behaviour; contrast; staging/prod settings run in container (Secure cookies, manifest static); CSP header (none observed on login page, arch s.6 asks for strict CSP, outside these tasks); concurrent token-consume race; password reset, timeout, consent (T-017 to T-019).

## Verdicts
T-013 Verified, T-014 Verified, T-015 Verified, T-016 Verified. No false developer claims found; no incident logged.

---
# Sprint 1 part 2: T-017 to T-020 (tester, 2026-11-30)
Method: re-ran everything myself. `docker compose run --rm test` = 131 passed; `ruff check` clean; `ruff format --check` 62 files formatted; `makemigrations --check --dry-run` = No changes detected. Live checks ran inside the app container against gunicorn and mailpit (urllib, throwaway users, deleted after; scratch script removed). Session age was shifted in the DB.

| Task | Criterion | Result | Evidence |
|---|---|---|---|
| T-017 | Generic response for unknown email | Pass | known and unknown both 200, bodies identical apart from the address; no mail for unknown |
| T-017 | Mail arrives in mailpit | Pass | 1 mail "Reset your Finance Tracker password" to the known address |
| T-017 | Only hash stored, expiring | Pass | DB: 64-char hash, raw value not found, TTL 30 min; expired token 410, garbage token 410 |
| T-017 | Single use | Pass | first valid POST 302; reuse GET 410, POST 410; old password rejected, new accepted; weak password 400; other session ended |
| T-017 | Resend throttle | Pass | 2 quick requests, 1 mail |
| T-017 | No secrets in logs (arch s.6 leaks via logs) | FAIL | see S1-5 |
| T-018 | 30-min idle enforced server-side | Pass | at 1801 s idle: status 401, normal page 302 to sign-in, session row deleted |
| T-018 | Polling does not extend | Pass | status polls at 25 min idle read 299 then 297 s; last_activity unchanged |
| T-019 | Entry blocked until consent | Pass | signed in without consent: `/` 302 to `/consent/`; POST without tick 400, 0 rows |
| T-019 | Recorded with time and version | Pass | 1 row, version 2026-11-30.1, given_at set |
| T-019 | Notice says 14 days; declined path | Pass | "14 days" in consent page; declined page 200, data still blocked |
| T-020 | Anonymous / no consent / consented walk | Pass | anon `/`, `/consent/`, `/consent/declined/` 302 to login; status 401; no consent 302 to consent; consented `/` 200; `/healthz/` public 200 |
| T-020 | User A cannot read B | Pass, limited | manager tests only (Consent is the only user-owned model; no HTTP data endpoint exists). Route-walk test skips routes with `<param>`. Each later model needs its own isolation test |

## Bugs
| ID | Severity | Finding |
|---|---|---|
| S1-5 | Medium | Raw password-reset token written to the app log. Repro: request a reset, open the link, submit a weak password; Django logs `Bad Request: /accounts/reset/<token>/` while the token is still LIVE (6 `Gone:` lines hold spent or garbage tokens; 7 matches in total). Anyone reading logs within 30 min could take over the account. Fix: redact the path in logging (filter on django.request) or avoid logging 4xx for this route. Sample (redacted): `Bad Request: /accounts/reset/***/`. |
| S1-6 | Low | Timeout fires about 1 s early: `int()` truncation means a session idle 1799.01 s is already signed out (1795 s still OK). |
| S1-7 | Low | Guard is opt-in per view (decorator); the route-walk test skips parameterised routes, so a new `<id>` data route without the decorator would not be caught. |

## Notes
- Stray `docs/04-plan.md-E`: a stale sed backup from 22:23 (T-013 to T-020 all "Not started"); not made by the developer's tasks, left untracked and not deleted. Safe to delete.
- Developer admitted a `cp` to /tmp (against the folder rule); no evidence beyond the admission; no data involved. Not logged as a false claim, but noted.
- Developer claims matched what I found (tests, counts, behaviour). No false claim; no incident logged.

## Not verified
Warning-dialog JS (session.js) and visual match to prototype (no browser). Real 30-minute wait (time shift only). Keyboard and screen reader. Gunicorn access-log config (only the Django log checked).

## Verdicts
T-017 FAILED (S1-5; set In progress), T-018 Verified, T-019 Verified, T-020 Verified (with S1-7 caveat).

---
# Round 2: T-017 re-verification (commit 44ecd50), 2026-11-30

| # | Check | Result | Evidence |
|---|---|---|---|
| 1 | `docker compose up -d --build app` | Pass | built, containers running |
| 2 | Live flow (urllib inside container, throwaway user) | Pass | first GET 302 -> /accounts/reset/set-password/; GET there 200; weak submit 400; valid submit 302 -> /accounts/login/; new password works, old does not; reuse of set-password 410; reuse of original token 410; garbage token 410; expired token 410; garbage verify 410 |
| 3 | Token in `docker compose logs app` | Pass | `grep -c -F <my token>` = 0. Log shows `Gone: /accounts/reset/***/`, `Gone: /accounts/verify/***/`, `Bad Request: /accounts/reset/set-password/` |
| 4 | Gunicorn access log | Pass | Dockerfile CMD has no --access-logfile, no gunicorn.conf.py, no GUNICORN env; 0 HTTP request lines in app log. Disabled by default |
| 5 | S1-6 boundary | Pass | tests 1799 s and 1799.01 s alive, 1800 s expired; 3 passed (time-shifted, not a real wait) |
| 6a | `docker compose run --rm test` | **FAIL** | 140 passed, 1 failed: `tests/integration/test_live_auth.py::test_live_password_reset_email_changes_password_and_link_is_single_use`, `assert 302 == 410` |
| 6b | ruff | Pass | `ruff check` All checks passed; `ruff format --check` 64 files formatted (run in test container with --no-cache, repo mount is read-only) |
| 6c | Mutation: remove `"filters"` from console handler | Pass | 1 failed (test_settings_attach_the_filter_to_the_console_handler), 4 passed |
| 6d | Mutation: `redact()` returns text unchanged | Pass | 3 failed (both 410-log tests, redact test). Both mutations restored with git checkout; `git status` clean |

## Bug S1-8 (new): live reset test not updated for the new redirect flow
- Steps: `docker compose run --rm test`.
- Expected: green suite. Actual: the live test POSTs the password to the emailed token URL; that URL now answers 302 (token move into session), so the password is never changed and the "link is single use" assertion sees 302 instead of 410. The behavior itself is correct (check 2); the test is stale and does not cover the real flow live.
- Severity: Medium (red regression suite; the live end-to-end reset test no longer tests the reset). The developer's change broke their own test and did not run or report the full suite.
- Fix: update the test to GET link, follow the redirect with the same cookie jar, POST to /accounts/reset/set-password/, then assert 410 on reuse.

## Residual risk R-1
Verify tokens (/accounts/verify/<token>/) still sit in the URL and are protected only by the log filter (reset tokens are now moved off the URL). A new log handler, proxy or access log added later leaks a live token for 24 h (single use, hashed in DB). Severity: Low-Medium for local; becomes Medium at deploy (reverse proxy access logs must redact or drop /accounts/verify/*). DevOps must be told.

## Not tested
Browser/JS, real 30-minute wait, the production proxy.

## Verdict
T-017: FAILED round 2 (one red test, S1-8). Product behavior passes every live check; status set to In progress. CEO must stop and report to the Owner. Throwaway user deleted (0 qa users remain).

## T-017 round 3 (commits 3dcdbcc, 338b738)
| Check | Result | Evidence |
|---|---|---|
| Diff scope | Pass | Only tests/integration/test_live_auth.py and docs/04-plan.md; no product code |
| Test strength | Pass (stronger) | No assertion removed; adds 302 + Location == /accounts/reset/set-password/ check and POST to set-password; old link still 410 |
| Build then full suite | Pass | `docker compose up -d --build app`; `docker compose run --rm test`: 141 passed |
| ruff | Pass | check: All checks passed; format --check: 64 files formatted |
| Mutation (uncommitted): `PasswordResetToken.consume` sets `used_at=None` (link reusable) | Pass (test caught it) | live reset test FAILED, 1 failed 5 passed |
| Revert and rebuild | Pass | `git checkout` of models.py; 141 passed; `git diff src/` empty; git status shows only docs/decisions.md (CEO's, not committed) |
| Smoke regression: sign-up, verify, login, consent and guard, reset, live | Pass | the 6 live tests in test_live_auth.py pass against the running container (no curl used) |

Not tested: browser/JS, real 30-minute wait, production proxy. No throwaway users created by this round (live tests use their own users; none made by hand).
Verdict: T-017 Verified (by tester). Bugs: none new. Incidents: none.
