# Android beta launch-day checklist

`/beta` and `android.html` ship **CLOSED**. Never edit states by hand; use the script.

1. Confirm the approved complimentary Pro window is verified in app/Play. Only then add the exact duration to the copy (tests currently forbid any duration).
2. Verify the Play opt-in URL loads for a tester account: https://play.google.com/apps/testing/com.eightyfiveblends.android
3. Confirm the Google Group (https://groups.google.com/g/85blends-android-beta) is joinable and its welcome message is correct; confirm Play Console tester list is that group.
4. (Optional) Add genuine screenshots per `docs/ANDROID-SCREENSHOTS.md`.
5. On a branch: `python3 scripts/set-beta-state.py open --confirm-open` (refuses unless both URLs are exactly the approved ones).
6. Update tests for the committed state only if the default is intentionally changed; otherwise run `python3 tests/check-site.py` and `git diff --check`.
7. Merge to `main`; wait for GitHub Pages to deploy.
8. Verify live: https://85blends.app/beta and /beta.html load; reload works; both buttons open correctly on an Android phone in Chrome and inside Instagram.
9. Post the Story/announcement; set the bio link to https://85blends.app/beta.

Roll back: `python3 scripts/set-beta-state.py closed`, merge.
