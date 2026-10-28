# Feature: Flutter seller app (Phase 11)

_Started 2026-10-28 · claude-opus-5-5 · Status: done (PR open)_

## Goal
A garment unit can do its job from a phone: log in with the same account as the website, photograph scrap, get a priced AI listing, publish it in under 60 s, and follow and update its orders. This covers PPT goals "same account on web and mobile" and "post in under 60 seconds".

## Approach
- **Structure:**
  - `ApiClient` is the only place that knows the API; its `http.Client` is injectable.
  - `Session` (`ChangeNotifier`) handles the token in `flutter_secure_storage`, restore via `/auth/me`, sellers only, and 401 → logout.
  - `PhotoPicker` wraps `image_picker`, so tests can supply a fake photo.
  - Screens are plain `StatefulWidget`s, reached through a tiny `AppScope` `InheritedWidget`; no state library.
- **Post scrap** uses the same three API steps as the web app will:
  - upload, then describe (shows the AI or starter-draft `notice`), then publish, sending the edited draft + `photoUrl` + `swatch` + `aiDraftToken`, so "AI kept" is recorded honestly
  - a stopwatch shows "posted in N s"
- **Orders:** "Mark picked up" appears only when the API's `allowedActions` includes `picked_up`. The buyer's phone appears only when the API reveals it (after payment).
- **Look:** the same tokens as `global.css` (ink / paper / crimson); ₹ with Indian grouping; 48 px+ touch targets; tooltips / semantic labels on icon buttons.
- **Web:** the semantics tree is always on, which also lets `playwright-cli` drive the Flutter canvas.

## Changes
| File | What changed |
|---|---|
| `mobile/` | new Flutter project (`flutter create`, Android + iOS + web) |
| `mobile/lib/**` | app code (see `mobile/README.md` code map) |
| `mobile/test/**` | 20 tests + 1 live test; `dart_test.yaml` (`live` tag) |
| `mobile/android/app/src/main/AndroidManifest.xml` | `INTERNET`, `usesCleartextTraffic` (dev), label "Reweave Seller" |
| `mobile/ios/Runner/Info.plist` | camera + photo-library usage strings |
| `mobile/web/index.html`, `manifest.json` | page title / app name |

## Test checklist
- [x] `flutter analyze`: no issues
- [x] `flutter test`: **20 passed**.
  - ApiClient: auth header, error messages, network failure, 401 handling, multipart upload, media URLs, ₹ format
  - Session: restore, buyer rejected, 401 → logout
  - Login: validation, server error, buyer turned away, seller logs in
  - Post scrap: full flow with request bodies checked, server error, weight validation
  - Order: mark picked up, no button/phone before payment, cancel confirmation
- [x] Live test against a running backend (`LIVE_API=…`), using the app's own client:
  - log in → upload → draft → publish L-1042 (221 ms API time)
  - a buyer pays
  - the seller sees the order and the buyer's phone, and marks it picked up
- [x] Web build in Chrome (Pixel 7 viewport) via `playwright-cli`:
  - log in with the demo account
  - post a lot through the file chooser → **"L-1043 is live · posted in 34 s"**
  - My orders → order detail with the revealed phone + timeline
  - a freshly paid ORD-2293 → "Mark picked up" → the server timeline is `placed → paid → picked_up`
- [x] The same account seen from the website's API: `/api/listings/mine` lists L-1043
- [x] `flutter build apk --debug` → `app-debug.apk` built
- [ ] **Not verified on a real Android phone or emulator** (no emulator image on this machine), and **not built for iOS** (no Xcode / CocoaPods)

## Bug found and fixed during testing
Four `setState(() => _future = …)` calls returned the Future from the setState callback. Flutter asserts against that in debug builds, which would have crashed pull-to-refresh and "Mark picked up" in debug. All four are now block bodies; the widget test caught it.

## Rollback
Revert the PR. The app is self-contained in `mobile/`; nothing else depends on it.

## Follow-ups
- Install the APK on a real Android phone (`--dart-define=API_BASE_URL=http://<laptop-LAN-IP>:8000`) and time a real camera post for the viva.
- Release build: signing key + `https` API URL (Phase 12 deploy).
