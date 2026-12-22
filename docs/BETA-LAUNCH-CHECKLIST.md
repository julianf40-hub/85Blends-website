# Android beta enrollment checklist

The December 2026 site has an **open Wave 1 waitlist** for US users with Android 10 or newer. Google Play testing is invite-only. Pausing the waitlist does not end the test. The public release is still ahead.

## Before opening or continuing enrollment

1. Confirm the [waitlist form](https://docs.google.com/forms/d/e/1FAIpQLSeOms9RxIt9rcM4zTHnVh5uGf1qxz3UK9eunAtO_0C7RnkKkQ/viewform) accepts responses and asks only for the details described in the [waitlist privacy policy](https://85blends.app/privacy.html#policy-beta-waitlist).
2. With a designated tester account, verify the invitation to the [private Google Group](https://groups.google.com/g/85blends-android-beta). Confirm the group is the tester list in Play Console.
3. With the same Google account, check the [Play opt-in page](https://play.google.com/apps/testing/com.eightyfiveblends.android) and the build it offers. Verify US eligibility, Android 10 minimum, voluntary participation and the request to stay opted in for at least 14 consecutive days.
4. Verify complimentary Pro in the actual distributed build. The current website promises it until January 31, 2027 with no payment or subscription. The reviewed Android release candidate ends the benefit at 5 PM Arizona time on January 31, 2027 (February 1 at 00:00 UTC). Confirm that date again before the cutoff.
5. If the benefit changes, update or remove the offer in `beta.html` and update the checks in `scripts/set-beta-state.py` and `tests/check-site.py` together. Opening and open-state checks fail at the recorded cutoff. A deployed static page does not update by itself.

## Choose the intended state

Use the script to change the four pages together. For an approved reopening, run the following locally.

```sh
python3 scripts/set-beta-state.py open --confirm-open
BETA_EXPECT_STATE=open python3 -B tests/check-site.py
```

To pause website enrollment, run the following instead.

```sh
python3 scripts/set-beta-state.py closed
BETA_EXPECT_STATE=closed python3 -B tests/check-site.py
```

Both checks simulate both states and verify visible enrollment links, eligibility, metadata, and the expiry boundary. A paused site can pass after the offer expires. The test defaults to closed if no state is specified.

**Pausing the site hides instructions and links.** It does not revoke existing URLs or change Google services. To stop enrollment, an authorized operator also needs to pause responses in Google Forms, restrict joining in Google Groups and review the Play Console testing track. Preserve access for current testers unless their removal is intended.

## Review before and after an approved release

- Run `node --test tests/*.test.cjs` and `git diff --check` in the checkout.
- Preview Home, Android, Beta and Support at phone and desktop widths. Check the primary actions, invitation shortcut, keyboard navigation and the [Android gallery](ANDROID-SCREENSHOTS.md). Keep page titles, shared previews and structured data accurate in both states.
- After an approved deployment, check [the canonical beta page](https://85blends.app/beta) and [the HTML URL](https://85blends.app/beta.html). Verify reloads, the Android Chrome flow and the guidance for opening the page from Instagram. Check that the paused site shows no form, group or Play enrollment actions.
