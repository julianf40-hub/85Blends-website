# Android beta launch-day checklist

`/beta` ships **CLOSED**. The only setting is `<body data-beta="closed">` in `beta.html`.

1. Confirm the 90-day (or approved) complimentary Pro window is verified in the app/Play setup. Add the exact duration to the page copy only after approval.
2. Verify the Play opt-in URL loads for a tester account in the Google Group: https://play.google.com/apps/testing/com.eightyfiveblends.android
3. Confirm the Google Group is open to join and that its welcome message is correct.
4. Change `data-beta="closed"` to `data-beta="open"` in `beta.html`; commit and merge to `main` (GitHub Pages deploys).
5. Open https://85blends.app/beta on a real Android phone in Chrome and in Instagram's in-app browser; click both buttons.
6. Post the Instagram Story/announcement and update the bio link to https://85blends.app/beta.
7. Optional: replace the "screenshots will be added" note with genuine Android screenshots.

To close again, set the value back to `closed`.
