# Reweave Seller (Flutter)

The thin **seller-only** mobile app for PRJ_53 Reweave. A garment unit logs in with the same account as the website, photographs leftover fabric, gets an AI-written priced listing, publishes it, and follows its orders.

| Screen | What it does | API |
|---|---|---|
| Login | sellers only; buyers/admins are told to use the website | `POST /api/auth/login`, `GET /api/auth/me` |
| My listings | your lots with photo, ₹/kg, weight, status; pull to refresh | `GET /api/listings/mine` |
| Post scrap | photo (camera/gallery) → weight, fibre, colour → **Generate listing** → edit → **Publish lot**, timed against the 60 s target | `POST /api/uploads/photo` → `POST /api/ai/describe` → `POST /api/listings` (+ `aiDraftToken`) |
| My orders | your sales with payout and status | `GET /api/orders` |
| Order | money, buyer (phone once paid), timeline, **Mark picked up** when allowed | `GET /api/orders/{id}`, `PATCH /api/orders/{id}/status` |

## Run it

Start the backend first (see `../backend/README.md`), then:

```bash
flutter pub get
# Android emulator (10.0.2.2 is your computer, as seen from the emulator)
flutter run --dart-define=API_BASE_URL=http://10.0.2.2:8000
# Chrome (add CORS_ORIGINS=http://localhost:5555 to the backend's .env)
flutter run -d chrome --web-port 5555 --dart-define=API_BASE_URL=http://localhost:8000
# A real phone on the same Wi-Fi: use your computer's LAN IP, e.g. http://192.168.1.20:8000
```

Demo login: `factory@reweave.in` / `123456`.

Build an installable Android file: `flutter build apk --dart-define=API_BASE_URL=https://<your-api-host>` → `build/app/outputs/flutter-apk/`.

## Code map

```
lib/
  main.dart                 app root: Login vs Home from the Session; returns to Login when a session ends
  app_scope.dart            hands api / session / photo picker to every screen (no state library)
  session.dart              login, saved token (flutter_secure_storage), 401 -> logout
  api/api_client.dart       every backend call; turns FastAPI errors into one readable message
  api/models.dart           User, Listing, ListingDraft, Order, OrderEvent
  photo_picker.dart         image_picker behind a small interface (tests swap in a fake)
  theme.dart                Reweave colours, ₹ formatting with Indian grouping, status labels
  widgets/common.dart       StateView (loading / empty / error), StatusChip, LotThumb, Banner
  screens/                  login, home (tabs), listings tab, post scrap, orders tab, order detail
test/                       widget + client tests on package:http's MockClient; live_api_test.dart hits a real backend
```

## Tests

```bash
flutter analyze
flutter test                                                            # 20 tests, no network
LIVE_API=http://127.0.0.1:8000 flutter test test/live_api_test.dart     # the full seller journey against a running backend
```

## Notes
- **Android:** `INTERNET` permission + `usesCleartextTraffic` so a dev build can reach a local `http://` API. Point release builds at `https://`.
- **iOS:** camera and photo-library usage strings are in `ios/Runner/Info.plist`. Building for iOS needs Xcode and CocoaPods, which weren't available when this was written, so it's untested.
- **Web:** the accessibility tree is always on (`main.dart`), so screen readers and browser test tools can see every control.
