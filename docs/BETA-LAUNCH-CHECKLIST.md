# Android beta launch-day checklist

`/beta` and `android.html` ship **CLOSED**. Never edit states by hand; use the script.

1. Confirm the approved complimentary Pro window is verified in app/Play. Only then add the exact duration to the copy (tests currently forbid any duration).
2. Verify the Play opt-in URL loads for a tester account: https://play.google.com/apps/testing/com.eightyfiveblends.android
3. Confirm the Google Group (https://groups.google.com/g/85blends-android-beta) is joinable and its welcome message is correct; confirm Play Console tester list is that group.
4. (Optional) Add genuine screenshots per `docs/ANDROID-SCREENSHOTS.md`.
5. On a branch: `python3 scripts/set-beta-state.py open --confirm-open` (refuses unless both URLs are exactly the approved ones).
6. Run `BETA_EXPECT_STATE=open python3 tests/check-site.py` (all validation still runs for both states), `node --test tests/fuel-math.test.cjs` and `git diff --check`. Without the variable the tests require CLOSED.
7. Merge to `main`; wait for GitHub Pages to deploy.
8. Verify live: https://85blends.app/beta and /beta.html load; reload works; both buttons open correctly on an Android phone in Chrome and inside Instagram.
9. Post the Story/announcement; set the bio link to https://85blends.app/beta.

## Rollback / pausing enrollment
`python3 scripts/set-beta-state.py closed`, merge. **This only hides the enrollment instructions and buttons on the website.** Anyone who already has the Group or Play opt-in link can still join. To actually stop new enrollments, also change access in Google Groups (e.g. set joining to invite-only / stop approving requests) and in Play Console (testing track/tester list). Those are manual steps by someone with that access. Closing the website does not remove existing testers; remove testers manually only if intended.
