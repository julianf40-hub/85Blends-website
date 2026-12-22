# 85Blends website

[85blends.app](https://85blends.app) is a static site. GitHub Pages serves `main`. Preview changes locally and review the desktop and mobile layouts before approving any publication.

## Local preview

Run this from the website root with Python 3, then visit [localhost](http://127.0.0.1:4173/). The small handler serves the extensionless [beta link](http://127.0.0.1:4173/beta) and `beta.html` from the same file. Press Ctrl+C to stop.

```sh
python3 - <<'PY'
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from urllib.parse import urlsplit

class Pages(SimpleHTTPRequestHandler):
    def translate_path(self, path):
        if urlsplit(path).path == "/beta":
            path = "/beta.html"
        return super().translate_path(path)

ThreadingHTTPServer(("127.0.0.1", 4173), Pages).serve_forever()
PY
```

## Checks

The approved **open waitlist** accepts Wave 1 requests from US users with Android 10 or newer. Testing on Google Play is by invitation. Opening the waitlist does not make the Android app publicly available.

```sh
BETA_EXPECT_STATE=open python3 -B tests/check-site.py
node --test tests/*.test.cjs
git diff --check
```

For a paused waitlist, run `BETA_EXPECT_STATE=closed python3 -B tests/check-site.py`. If the variable is omitted the check requires a closed waitlist. Both commands also simulate the opposite state on Home, Android, Beta and Support. To change states, follow the [Android enrollment checklist](docs/BETA-LAUNCH-CHECKLIST.md).

The static checks compare Terms text with `origin/main` in a Git checkout. An exported archive uses a saved fingerprint of the same text and can skip `git diff --check`. Check pricing, release status and the enrollment links on real devices before release. The automated tests do not check the external stores or access settings.

## Keeping the site current

- Check the US App Store listing before advertising iPhone versions, pricing or Pro features. Keep release candidates separate from available features.
- Check the actual Android build distributed to testers before changing supported devices, features or the complimentary Pro cutoff. The site does not change its text automatically when the cutoff passes.
- Compare support and deletion instructions with the [privacy policy](privacy.html) when app data practices change. Confirm the public HTTPS pages before using their URLs in store listings.
- `assets/site.css` and `assets/refresh.css` define the shared layout and typography. Local font licenses are in `assets/fonts/`. Keep shared headers and footers consistent.
- `assets/site.js` controls navigation and the calculators. `assets/fuel-math.js` contains the calculations. The home and Features examples use `assets/example.js`. Calculator styles live in `assets/calculator.css`.
- `assets/beta.css` and `assets/shots.css` style Android and enrollment content.

## App imagery

Use genuine captures for each platform. Screens show examples and may differ from the current release. Prices and fuel readings are illustrative. Follow the [Android gallery notes](docs/ANDROID-SCREENSHOTS.md) when replacing Android images. Keep Trip Planner illustrations labeled.

The desert scene is illustrative artwork. The About page uses the Arizona Charger photo. The widget and reporting links show existing 2.4.0 promotional images. The former pump-screen.webp is unused because its displayed gallons disagree. The interactive example uses the same math as the full calculator.

To regenerate the focused iPhone images, install Pillow and run the command below. The source directory should contain `calculator-screen.png`, `stations-screen.png` and `pump-instructions.png`. Garage, Fuel Log and Reminders are cropped from the site’s source artwork.

```sh
python3 scripts/optimize-images.py --source-dir /path/to/original/screenshots
```
