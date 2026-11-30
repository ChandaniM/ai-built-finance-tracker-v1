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
