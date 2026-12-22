# Android screenshot gallery

The Android overview and beta pages use the same three genuine Android test captures from November 2026. The examples show demo data and may differ from the latest beta. They illustrate features without claiming that the captures all came from one build.

| Source capture | In assets/ | Displayed content | Encoded size |
| --- | --- | --- | --- |
| `01-calculator-build25-11d636a.png` | `android-calculator.webp` | E30 selected for a quarter-full 16-gallon demo tank | 600 × 1334 |
| `03-stations-phoenix-25mi.png` | `android-stations.webp` | Phoenix station map at 25 miles | 600 × 1067 |
| `04-fuel-log-demo.png` | `android-fuel-log.webp` | Sample 12-gallon fill-up | 600 × 1067 |

## Replacing a capture

1. Use an unmodified screenshot of an 85Blends Android build. Keep iOS captures, mockups and debug overlays out of this gallery.
2. For stations, search manually for a city or public landmark. Exclude precise location markers and personal addresses. Preserve map attribution.
3. For Garage and Fuel Log, use demo vehicles and fill-ups. Check the entire screen for account details, identifiers, notifications and private vehicle information.
4. Export a metadata-free WebP, keeping the original aspect ratio. Run this command from the site root, substituting the new filename and destination as appropriate.

   ```sh
   convert input.png -resize 600x -strip -define webp:method=6 -quality 90 assets/android-calculator.webp
   ```

5. Update the image dimensions, descriptions, captions and full-size links in both `android.html` and `beta.html`. If the aspect ratio changes, adjust the column proportions in `assets/shots.css` to keep the heights aligned.
6. Run `BETA_EXPECT_STATE=open python3 -B tests/check-site.py` for the current waitlist or use `BETA_EXPECT_STATE=closed` when paused. Check the three columns on desktop, the horizontal scrolling gallery on mobile and the full-size image links using keyboard navigation.
