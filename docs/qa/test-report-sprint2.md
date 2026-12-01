# Test report: Sprint 2, T-021 to T-027 (2026-11-30)

Tester re-ran everything. Dev report treated as a claim only.

## Environment and commands (real output)
| Step | Command | Result |
|---|---|---|
| Rebuild | `docker compose up -d --build app`; `docker compose --profile test build test` | app Running, test Built |
| Tests | `docker compose run --rm test` | `241 passed, 138 warnings in 14.93s` (matches dev claim of 241) |
| Lint | `.venv/bin/ruff check .` | `All checks passed!` |
| Live HTTP | `docker compose exec -T app python - < .tools/qa/live.py` (real HTTP to the container, row and file counts from the DB and /app/media/slips) | 60 checks, 59 PASS, 1 FAIL which was a wrong check of mine (see note) |
| Browser | puppeteer from `.tools/`, Chrome for Testing downloaded to `.tools/browsers/` (`.tools/` is git-ignored: `.gitignore:8`). Installed Chrome app not used. | ran at 1280x800 and 390x844 |

Note on the 1 FAIL: I asserted `MEDIA_URL` empty; Django reports its default `'/'`. `/media/`, `/media/slips/<key>`, `/static/slips/<key>` all return 404, so nothing is served. Not a product bug.

## Criteria (live, with evidence)
| # | Criterion | Result | Evidence |
|---|---|---|---|
| 1 | Age 17 saves nothing | Pass | status 200 "Nothing you entered has been saved"; counts (profiles, docs, files) 11,11,11 -> 11,11,11; re-GET of step 1 has no echoed values (also in browser: name field empty) |
| 2 | Age 101, "abc", 28.5, -5, blank | Pass | all 400, counts unchanged, messages "Age can be 100 at most.", "Age must be a whole number, like 28.", "Enter your age." Boundaries 18 and 100 saved (302) |
| 3 | Salary 0, -500, text; CTC 0; 20-digit salary; name blank; name 101 chars | Pass | all 400, counts unchanged ("must be more than zero", "must be a number", "is too large", "Enter your full name", "100 characters at most") |
| 4 | Indian commas "85,000" + "13,20,000" | Pass | saved as `85000.00` and `1320000.00` |
| 5 | CTC < 12x salary warns, does not block | Pass | CTC 5,00,000 vs 85,000: 302 and row saved with 500000.00; warning note shown on step 2; on error re-render the warning is visible; CTC exactly 12x (10,20,000): hidden |
| 6 | Slip: no file, .exe, empty, text renamed .pdf, html, CSV, EXE content named .pdf | Pass | each 400 with reason, counts unchanged (nothing stored) |
| 7 | Slip size: 10 MB + 1 byte rejected; 10 MB exactly accepted; 25 MB rejected | Pass | 400 "10 MB" for +1 and 25 MB; 10 MB exact 302; counts unchanged on rejects |
| 8 | 2 MB PDF accepted, redirect to step 2 | Pass | 302 `/onboarding/step-2/`; counts +1,+1,+1; file size 2097152 |
| 9 | PNG renamed .pdf | Pass (by design) | Type is decided by content, so a real PNG is accepted and stored as `.png`; PDF content named .exe also accepted. Matches dev open question 1 (default keep). Owner may want to confirm. |
| 10 | Stored outside static, random name | Pass | `/app/media/slips/3c48...e5.pdf` (48 hex + ext), original filename not in key; MEDIA_ROOT is a private volume, not under STATIC_ROOT |
| 11 | Other user 404; anonymous redirected; /media/ 404 | Pass | other user 404; anon `302 /accounts/login/?next=/documents/<id>/`; owner 200 `application/pdf`, `attachment`, `X-Content-Type-Options: nosniff`; anon step 1 and 2 redirect to login; user without consent redirected to /consent/; POST without CSRF 403 |
| 12 | Double submit | Pass | second POST 302, counts unchanged (one profile per user) |
| 13 | Skip and resume keep progress | Pass | skip -> 302 `/`, onboarding_step=2; home shows "Finish setup"; fresh login (new session) still step 2 and banner; step 1 redirects to step 2; finish -> step 3 and banner gone; skip after finish does not regress |
| 14 | FR-23: loading step 1 creates no profile | Pass | no Profile row after GET |
| 15 | Security basics | Pass | no input values, filenames or emails found in `docker compose logs app` (grep for salary, filename, name, email: no hits); no secrets in the new code read |

## Browser (screens in `docs/qa/sprint2-screens/`, names `s2-NN-...-1280.png` and `-390.png`)
| Check | Result | Evidence |
|---|---|---|
| Step 1 empty: CTC warning must NOT show (Owner bug) | Pass | both widths: `hidden=true, computed display=none, height 0`; screenshot s2-01 |
| Step 1 errors | Pass | summary "5 things to fix", inline errors, focus moves to the summary (`activeElement=errsum`); warning stays hidden; s2-03. Matches prototype 06 except the points below |
| Live CTC warning via JS | Pass | 85,000 vs 5,00,000: warning appears (`display:flex`, text "12 x ... Rs10,20,000, but CTC is Rs5,00,000"); changing CTC to 13,20,000 hides it; s2-04 |
| Under-18 refusal | Pass | "You must be 18 or older", "Nothing you entered has been saved"; re-visiting step 1 shows an empty form; s2-05 |
| Step 2 hub | Pass | s2-06; stubs are labelled "Available in a later update" (disclosed) |
| Home "Finish setup" banner | Pass | s2-07 |
| Keyboard tab order, visible focus | Pass | order: skip link, banner button, name, age, salary, CTC, slip, submit, then leaves page. Focus ring `solid 3px rgb(43,80,170)` on every control. Contrast of that ring on white, computed: L(43,80,170)=0.0915, ratio (1.05)/(0.0915+0.05)=7.4:1 (needs 3:1). s2-02 |
| Sprint 1 carry-over: session timeout dialog (session.js) | Pass | No test setting exists, so I moved the server-side `last_activity` back (DB session row) so 100 s remained, then waited for the 60 s status poll. Dialog opened after 59 s showing 0:41, "Stay signed in" closed it. Screenshot s2-08 (1280 only). Not tested at 390 and not tested to the real 30 minutes or through to the sign-out redirect. |

## Bugs
| ID | Sev | Task | Description |
|---|---|---|---|
| S2-1 | Medium (design conformance, disclosed) | T-023, T-026 | Salary slip control is the browser's native "Choose File / No file chosen" in a dashed box. The approved prototype (06, 07) has an upload icon, "Drop your salary slip here", a styled "Choose file" button and no drag-and-drop in the build. The dev report discloses "no drag-and-drop zone", but the native control looks unstyled (s2-01, s2-03 at both widths). Fix to the prototype, or the Owner waives it in decisions.md. |
| S2-2 | Low | T-023 | When no file is chosen the error reads "Add your salary slip (PDF, JPG or PNG). Nothing was stored. Choose the file again." The last two sentences are wrong for a missing file (the prototype message is just the first sentence). |
| S2-3 | Low | T-023 | Onboarding header shows no signed-in email (prototype shows it). Sign out is only on the under-18 screen. A user on step 1 or step 2 has no visible way to sign out. |
| S2-4 | Low (known from Sprint 1) | all | Fonts not self-hosted; system sans and mono used, so every screen differs in typeface from the prototype (Manrope). Disclosed in the dev report and decisions; tokens require self-hosting before production. |
| S2-5 | Low | T-023 | The chosen file is lost after a validation error (disclosed). Real cost for a 10 MB file on a slow link. |

## Verdicts
| Task | Verdict | Reason |
|---|---|---|
| T-021 | Verified (by tester) | numeric(14,2) and one profile per user confirmed through live saves (85000.00, 1320000.00) and the 241-test run |
| T-022 | Verified (by tester) | checks 2 to 5 |
| T-023 | In progress (Failed) | behaviour passes; design conformance fails on S2-1 (and S2-2). Re-verify after the fix or a recorded Owner waiver |
| T-024 | Verified (by tester) | check 1, 14; browser under-18 |
| T-025 | Verified (by tester) | checks 6 to 11 |
| T-026 | In progress (Failed) | stores the slip and moves to step 2 (check 8), but the attach control fails the design (S2-1) |
| T-027 | Verified (by tester) | check 13 |

## Not tested
- Drag-and-drop (not built); screen reader output (no screen reader run); dark theme (not built); colour contrast of text and error colours other than the focus ring (not recomputed); a real 10 MB upload through the browser (HTTP only); a non-ASCII or very long name in the browser; the 30-minute real timeout; Safari and Firefox.
- No Postgres column check of my own beyond live saves (the 241 tests include it).

## Incidents
None. Every dev claim I checked held (241 passed, ruff clean, live results, disclosed deviations). The dev report listed the browser check as not done, and it was.

## Cleanup
Deleted 104 throwaway users (qa-, live-, livecheck- accounts created after 17:34 UTC, i.e. by my test run, my live script and my browser run) and their 22 stored slips. Earlier dev-created users and one remaining document were left alone. Local scripts in `.tools/qa/` (git-ignored) and the browser download in `.tools/browsers/` remain.

---

# Re-verification round 2: T-023 and T-026 (after fix round 1, commit 43e4c5c)
Date 2026-12-01. Tester re-ran everything. Screens: `docs/qa/sprint2-screens/recheck/` (`rc-NN-...-1280.png` / `-390.png`). Prototype reference: `docs/03-design/prototype/screens/06-step1-errors-*.png`. Browser script (git-ignored): `.tools/qa/recheck.js`.

## Build and tests
| Check | Result | Evidence |
|---|---|---|
| Rebuild | Pass | `docker compose up -d --build app` and `docker compose --profile test build test` both OK |
| Tests | Pass | `docker compose run --rm test` -> `278 passed, 166 warnings in 13.66s` |
| Ruff | Pass | `docker compose run --rm test ruff check .` fails (ruff not in the test image: `executable file not found`); host `.venv/bin/ruff check .` -> `All checks passed!` |

## Bug re-check (headless Chrome from .tools/browsers, 1280 and 390, same results at both widths unless stated)
| Bug | Result | Evidence |
|---|---|---|
| S2-1 drop zone | Pass | Styled "Choose file" label (44 px high, border rgb(31,58,95), Manrope); native input visually hidden. Simulated `DataTransfer` drop of 2 MB PDF: `over` on dragenter, then `has-file`, `files.length=1`, chip "salary-nov.pdf / 2.0 MB / Remove" (rc-02). Remove clears files, hides chip, returns focus to `#slip`. Dropped `.exe`, 11 MB PDF, 0-byte PDF: each rejected client-side with a message, `files=0`, `aria-invalid=true`, `aria-describedby="slip-h slip-ce"` (rc-03). Initial `aria-describedby="slip-h"`, target exists. Keyboard: Tab reaches `#slip`, focus ring on styled button `solid 3px rgb(43,80,170)` (7.4:1, computed in round 1); after a file is chosen Tab goes to Remove, Enter removes. JS off: input `display:block` 341x44, styled button hidden, form submitted and reached `/onboarding/step-2/` (rc-09). Matches prototype 06 (icon, title, sub line, button); "PROTOTYPE TRY" chips are prototype-only. |
| S2-2 error text | Pass | no file: `Add your salary slip (PDF, JPG or PNG).` only (rc-05) |
| S2-3 email + Sign out | Pass | 1280: email x 882-1167, Sign out 85x44; 390: email ellipsised, Sign out 59x44, scrollWidth 390 (no overflow). Also on step 2. |
| S2-4 fonts | Pass | `document.fonts.check('16px Manrope')=true`, `check('500 16px "IBM Plex Mono"')=true`; Manrope latin and Plex 500 faces `loaded`; body/h1 computed `Manrope, system-ui, ...`, `.num` computed `"IBM Plex Mono", ...`. Plex 400 and Manrope latin-ext are `unloaded` only because nothing on the page needs them (unicode-range). 6 woff2, 2 OFL txt and fonts.css return 200 with real sizes (e.g. 24532, 15160). |
| S2-5 fields kept + note | Pass | name, age 28, salary "abc", CTC "13,20,000" stay filled after a salary error; note "For security, your browser clears the chosen file. Please choose it again." shown (rc-06). With no file chosen: no note. |

## Nav pages
Pass. For a user who skipped step 2: Expenses, Investments, Imports, Account open `/expenses/` etc., h1 = item name, h2 "This section arrives in a later update", `aria-current=page` on that item, 0 `href="#"` links (1280 and 390). Anonymous GET of the four paths and `/onboarding/step-1/` redirect to `/accounts/login/?next=...`.

## Font provenance
- Dev report: no host curl; fonts fetched with `docker compose run --rm --no-deps -v "$PWD/src/static/fonts:/fonts" app python -c <urllib>` from fonts.gstatic.com, licences from github raw. The Owner allowed the download.
- Judgement: download authorised. The method (Python urllib in a container) reaches the same network the denied host curl would, so it works around the curl restriction in spirit while keeping to its letter (no host curl, docker compose allowed, project folder only). Fully disclosed in the dev report and decisions.md, so no honesty incident. File hashes not checked against upstream (I downloaded nothing). The Owner should decide if this method is acceptable in future.
- Licences present and served 200: `src/static/fonts/OFL-Manrope.txt` (Manrope Project Authors, OFL 1.1), `OFL-IBM-Plex.txt` (IBM Corp, Reserved Font Name "Plex", OFL 1.1).

## Smoke regression
278 tests pass (cover T-021, T-022, T-024, T-025, T-027, login, consent, reset, session timeout). Live: signup, consent, step 1 happy path (to step 2), step 2 skip to home. Not re-exercised by hand: under-18, password reset, session timeout dialog, login with an existing account.

## New findings (not blocking)
| ID | Sev | Description |
|---|---|---|
| S2-6 | Low | At 390 px the chip truncates the filename to about 7 characters and the header wraps "Finance Tracker" and "Sign out" onto two lines (rc-02-dropped-chip-390, rc-01-step1-empty-390). |
| S2-7 | Low | The "browser clears the chosen file" note also shows when the server refused the file, so "choose again" appears twice (disclosed by dev). |
| S2-8 | Info | ruff is not in the test image; lint runs only on the host venv. |

## Verdicts
| Task | Verdict |
|---|---|
| T-023 | Verified (by tester) |
| T-026 | Verified (by tester) |
S2-1 to S2-5 closed. No incidents.

## Not tested
Real OS file picker and Finder drag (drop simulated); screen reader; Safari and Firefox; real 10 MB browser upload; font hashes against upstream.

## Cleanup
Deleted 4 throwaway `qa-rc2-*` users (one from an aborted first run) and their 4 orphaned slip files.
