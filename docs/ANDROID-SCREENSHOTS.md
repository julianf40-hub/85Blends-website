# Genuine Android screenshots for /beta

Only real captures from an 85Blends Android build may be used. Never reuse iOS imagery or generate UI.
The Alpha 4.4 captures (Ally: `Documents\Codex\2026-12-10\a44-phase6b-note9`) were not reachable from the cloud session.

## Please supply (3 portrait PNG/JPG files, device-native resolution)
1. `android-calculator.png` — Calculator with a sample blend result.
2. `android-stations.png` — Pro Stations list or map.
3. `android-garage.png` — Garage **or** Fuel Log (say which).

## Sanitize before sending
- Stations: use a manual city-level search (or a well-known public landmark). No "my location" dot, home/work addresses or street-level map near you.
- Garage/Fuel Log: synthetic vehicle (e.g. "Sample Truck"); no VIN, plate, odometer you want private, or real fill-up history.
- No account email, device name/serial, notification-bar content, tokens or debug overlays. Hide or crop the status bar if it shows anything personal.

## Publishing steps (we do these after you supply the files)
1. Convert to optimized WebP into `assets/android-calculator.webp`, `android-stations.webp`, `android-garage.webp` (~520px wide, with alt text describing the screen).
2. Replace the `<!-- SCREENSHOTS ... -->` comment in `beta.html` ("What you'll test") with:

```html
<ul class="shot-grid">
<li><figure><img src="/assets/android-calculator.webp" alt="85Blends Android calculator showing a blend result" width="520" height="1080" loading="lazy"><figcaption>Calculator</figcaption></figure></li>
<li><figure><img src="/assets/android-stations.webp" alt="85Blends Android Pro Stations list" width="520" height="1080" loading="lazy"><figcaption>Pro Stations</figcaption></figure></li>
<li><figure><img src="/assets/android-garage.webp" alt="85Blends Android Garage" width="520" height="1080" loading="lazy"><figcaption>Garage</figcaption></figure></li>
</ul>
```
Layout CSS (`.shot-grid`) is already in `assets/beta.css`: 3 columns on desktop, swipeable row on phones.
The site check fails if an Android page references a missing image or an iOS asset.
