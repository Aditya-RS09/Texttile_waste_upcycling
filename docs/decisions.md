# Decisions

## 2026-12-02 · GPT-6 · Demo payments require an active hold

The simulator produces an outcome on demand, so it checks the reservation under the order lock. An expired or cancelled order needs a fresh reservation. Buyers can retry a decline on the same hold and see a clearly labelled demo receipt after completion.

## 2026-12-02 · GPT-6 · Razorpay capture is required

Checkout authorization can arrive before capture. Verify a callback with the stored gateway order ID, then use a provider lookup or a signed capture event before the order moves to paid. Lock the listing, order and payment in that order so simultaneous callbacks and the reservation flow agree. Keep the simulator available for an unconfigured local server and accept complete test-mode credentials together for the release demo.

## 2026-12-02 · GPT-6 · Listing photo storage and retry

Keep the existing single primary listing photo and local upload paths. Deployment uses a persistent volume, which keeps the current mobile and web clients compatible. The editor keeps the output of a successful upload so a save retry does not create another file. The listing service reuses the same photo record on an ambiguous save retry.

_Newest first. Log the why, not just the what._

### 2026-10-28 · Forgot password: a help page + an admin CLI script, no reset endpoint
- Context: Phase 10. "Forgot password?" was plain text. This version has no e-mail or SMS service (out of scope in the PRD).
- Options: a web "reset" form with no proof of identity; a dev-only reset endpoint; e-mail links (needs a mail provider); a help page plus an operator script.
- Decision: `/forgot-password` explains what to do. The admin checks who is asking (e.g. calls the phone on the account) and runs `python -m scripts.reset_password <email>`, which prints a temporary password.
- Why:
  - A reset form without proof would let anyone take over any account.
  - A web endpoint, even a dev-only one, is a backdoor risk once deployed.
  - The script needs shell access to the server, which only the operator has.
  - It changes no auth code: it uses the existing `hash_password`.
- Revisit: add e-mailed reset links (signed, single-use, 30-minute token) when a mail provider is chosen.
- Made by: claude-opus-5-5

### 2026-10-28 · Web screens: no new libraries, native dialog, drafts survive navigation
- Context: Phases 7–10 add about 15 web pages in a few days. The global rules say to ask before adding big dependencies.
- Options:
  - UI kit / form library / data-fetching library, or plain React with small local helpers.
  - Modals: a library, or the browser's `<dialog>`.
  - Unsaved post: block navigation (needs a router rewrite to `createBrowserRouter`), or keep the draft in `sessionStorage`.
  - Web tests: add Vitest + Testing Library, or `vite build` + scripted playwright-cli checks.
- Decision: plain React + `useApi`/`format`/`labels` helpers; `<dialog>` with `showModal()`; `sessionStorage` draft restore + a `beforeunload` warning; playwright-cli checks recorded in each feature doc.
- Why:
  - Zero new dependencies, and every helper is a short file Aditya can read in the viva.
  - `<dialog>` gives focus trapping and Esc for free.
  - Restoring the draft is kinder than a "you'll lose your work" prompt, and needs no router change.
  - Browser checks exercise the real API, which a mocked unit test wouldn't.
- Revisit: add Vitest if the web logic grows beyond what the browser checks cover.
- Made by: claude-opus-5-5

### 2026-10-28 · Flutter app: no state library, injectable client, semantics always on for web
- Context: Phase 11, a five-screen seller app built in a day that must be testable without a device.
- Options:
  - State: Riverpod/Bloc/Provider, or plain `setState` + one `ChangeNotifier` + an `InheritedWidget`.
  - Testing: mock at the screen level, or inject `http.Client` and use `MockClient` so the real `ApiClient` runs.
  - Web checks: screenshots only, or keep Flutter's semantics tree on so a browser tool can drive the app.
- Decision: plain Flutter; `MockClient` under the real client; `SemanticsBinding.ensureSemantics()` on web.
- Why:
  - Fewer dependencies and less to explain in the viva.
  - The tests exercise the exact code that talks to the API.
  - Semantics also means screen readers work.
  - It made a full end-to-end check possible in Chrome (log in → post → mark picked up), with no emulator.
- Revisit: add a state library only if the app grows beyond the thin scope.
- Made by: user (scope) / claude-opus-5-5

### 2026-10-28 · Dashboards: null over fake, AI-kept counts real AI only, Python aggregation
- Context: Phase 5. The PPT shows numbers (CO₂ avoided, "62% below new fabric", "91% AI kept", "88% matches useful") that the system must now produce honestly.
- Options:
  - Missing factors: show 0, show estimates, or return `null`.
  - AI-kept %: count every published draft, or only real AI drafts.
  - Aggregation: SQL GROUP BY with dialect-specific date functions, or Python over the user's rows.
- Decision:
  - `null` (the UI shows "—") whenever the underlying data doesn't exist yet: placeholder factors, no AI drafts, no ratings.
  - AI-kept % uses only lots whose signed draft came from the AI.
  - Python aggregation over the user's own rows.
- Why:
  - An examiner can ask where any number comes from; `null` is defensible, an invented figure isn't.
  - Counting the rule-based fallback would inflate the AI metric.
  - Python aggregation behaves the same on SQLite and MySQL and is trivially fast at this scale.
- Revisit: move to SQL aggregates if a user ever has thousands of orders.
- Made by: claude-opus-5-5

### 2026-10-28 · Matching: a transparent weighted score with reasons
- Context: the PPT cites recommender-systems literature; the demo needs explainable matches.
- Options: an ML model / embeddings, or a hand-weighted score.
- Decision: 0.6 interests overlap + 0.25 business type + 0.15 same state. Every match returns its reasons; 👍/👎 is collected for accuracy. A new lot alerts buyers scoring ≥ 0.4.
- Why: explainable in one slide, no training data needed, and the feedback table gives data for a smarter model later.
- Made by: claude-opus-5-5

### 2026-10-28 · Order moves: one endpoint, rules as data, buttons from `allowedActions`
- Context: Phase 4. Seller, admin and buyer each make some order moves; the web app must never show a button that fails.
- Options: separate endpoints per action/role (`/admin/orders/...`, `/seller/...`), or one `PATCH /orders/{id}/status` driven by a transition table.
- Decision:
  - One endpoint and one `TRANSITIONS` table (`services/order_rules.py`).
  - Every order response carries the caller's `allowedActions`.
  - Refunds call the gateway before any DB change.
  - A refund before pickup relists the lot.
  - Contacts are revealed while the order is paid/moving.
- Why:
  - The rules live in one readable place, which is easy to explain in the viva.
  - The UI can't drift from the server.
  - A failed refund can't leave a "refunded" order with money still taken.
  - A lot refunded before pickup never left the factory.
- Revisit: if real delivery partners join, add a `partner` role to the table rather than new endpoints.
- Made by: claude-opus-5-5

### 2026-10-28 · Orders: conditional-UPDATE reservation, keys decide the payment mode, lazy expiry
- Context: Phase 3, the core transaction.
- Options:
  - Reservation: row lock (`SELECT … FOR UPDATE`), or a conditional `UPDATE … WHERE status='live'`.
  - Payment mode: a `PAYMENTS_MODE` setting, or "keys present = Razorpay".
  - Expiry: a background scheduler, or releasing lazily on read.
  - Signature check: SDK utility, or our own HMAC.
- Decision:
  - The conditional UPDATE with a rowcount check.
  - The mode is derived from the keys alone; the simulate route answers 404 whenever keys are set.
  - Lazy release at the start of every read that shows lots or orders.
  - Own `hmac.compare_digest` over raw bytes, using the same formula as `razorpay.Utility`.
- Why:
  - The conditional UPDATE is portable (SQLite and MySQL), needs no explicit locks, and is easy to prove with a race test.
  - With one switch, a keyed deployment can't be left accidentally accepting fake payments. "Rollback" = empty the keys.
  - Lazy expiry needs no extra process on a free host, and every read sees correct state.
  - The webhook must be checked on the exact raw bytes.
- Revisit: add a periodic release task if lots ever sit in `reserved` long enough to matter for dashboards between reads.
- Made by: claude-opus-5-5

### 2026-10-28 · AI drafts: rules decide the price, signed drafts measure "AI kept"
- Context: Phase 2. The AI suggests a listing and a price; the PPT promises "85% of AI descriptions kept without editing".
- Options:
  - Price: trust the model, or clamp it with a reference table.
  - Measuring "kept": trust a flag the browser sends, store drafts in a new table, or sign the draft.
  - Model: hard-code it, or make it a setting.
- Decision:
  - Price = reference price × grade (A 1.15 / B 1.00 / C 0.70); the AI may move it within 0.5–1.75×, otherwise it's clamped and flagged.
  - The draft is returned as a JWT signed with a separate key (JWT secret + `:ai-draft`); publish verifies it and compares title + description.
  - The model is set by `OPENAI_MODEL` (default `gpt-5.5`, from the SDK docs).
  - New-fabric price and CO₂ factor are seeded as 0 (PLACEHOLDER), not invented.
- Why:
  - Clamping keeps prices explainable in the viva and protects against a misread photo.
  - Signing makes the 85% metric tamper-proof with no extra table.
  - A different key means a draft token can never authenticate.
  - Model names and prices change, so it's a setting.
  - Zeros are honest until Aditya supplies citations.
- Revisit:
  - the band, if real AI prices are routinely clamped
  - the default model, once a key is available to test
- Made by: claude-opus-5-5

### 2026-10-28 · Listings: soft withdraw, login-only browse, photos only from our uploads
- Context: Phase 1 listings API.
- Options for removing a lot: hard delete vs a `withdrawn` status. For browse: public vs logged-in only. For photos: any URL vs only URLs this server stored.
- Decision:
  - withdraw is a soft delete, allowed only while a lot is `draft`/`live` (409 once reserved or sold)
  - browse needs a login
  - `photoUrl` must match a file `storage.save_photo()` wrote
- Why:
  - A soft delete keeps order history intact.
  - The app is behind login anyway, and browse marks `isSaved` per buyer.
  - Restricting photo URLs blocks hot-linking and path tricks.

  Revisit browse if the landing page later needs public listings.
- Made by: claude-opus-5-5

### 2026-10-28 · Work split into 12 phase PRs across 4 lanes
- Context: end-to-end build with about 16 days to the viva.
- Options: one big branch; many small PRs in sequence; small PRs in parallel lanes.
- Decision: one PR per phase (`implementation-plan.md`), in lanes (backend, web, mobile, ship) that overlap where dependencies allow.
- Why: reviewable diffs (global rule "one change per request"), easy rollback by reverting a PR, and parallel progress. Revisit if merge conflicts between lanes get frequent.
- Made by: user (approved approach) / claude-opus-5-5

### 2026-10-28 · AI and payments must work without keys
- Context: no OpenAI or Razorpay keys yet; the demo must not depend on them.
- Options: wait for keys; mock only in tests; build real + fallback paths.
- Decision: real OpenAI and Razorpay test-mode code, plus a rule-based AI draft and a **simulated payment mode**. The simulated route exists only when no Razorpay keys are configured.
- Why: unblocks the build and the demo; plugging in keys later needs no code change. Making the route conditional means it can never be a payment backdoor in a keyed deployment.
- Made by: user / claude-opus-5-5

### 2026-10-28 · Keep the current design; make everything functional and responsive
- Context: the request was to make "every button different and responsive".
- Options: keep the liquid-glass design and make it work; redesign.
- Decision: keep the design tokens and components, build every missing screen, remove all dead buttons, and add a bottom tab bar under 660 px.
- Why: the existing design is solid and already presented at Review-1; a redesign would eat days for no grading gain.
- Made by: user / claude-opus-5-5

### 2026-10-28 · Flutter app is a thin seller app
- Context: the brief and the PPT promise a mobile app; the deadline is tight.
- Options: thin seller app; full parity with web; skip.
- Decision: login, camera post with AI, my listings, my orders.
- Why: the camera is the real reason for mobile, and this covers "same account on web and mobile" at about a quarter of the cost of full parity.
- Made by: user / claude-opus-5-5

### 2026-10-28 · Logistics and payouts are simulated
- Context: no delivery-partner API chosen; real payouts need RazorpayX + KYC.
- Decision: the admin advances orders `in_transit` → `delivered`; "Withdraw" marks delivered payouts `settled`.
- Why: honest, demoable, and keeps the state machine real. Revisit only if the panel insists on a live integration.
- Made by: claude-opus-5-5 (from the review; accepted with the plan)

### 2026-10-17 · Money as integer paise, camelCase JSON, enums equal to the frontend's
- Context: designing the backend contract in PR #1.
- Decision: `*_paise` integer columns; Pydantic `alias_generator=to_camel`; enum values copied from `flow/src/data/*.js`.
- Why: Razorpay works in paise (no float errors), and the React app needs few changes.
- Made by: claude-opus-5-5

### 2026-10-17 · Stack follows the university brief
- Decision: React + FastAPI + MySQL + Flutter + Razorpay, with OpenAI for the AI module (PPT). JWT bearer auth for web and mobile alike.
- Why: the stack is fixed by the problem statement; JWT works the same for both clients.
- Made by: brief / claude-opus-5-5
