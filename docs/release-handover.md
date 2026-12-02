# ReWeave release handover

## Review and roll back

1. Review [baseline PR #15](https://github.com/Aditya-RS09/Texttile_waste_upcycling/pull/15) into `main`, then [photo PR #16](https://github.com/Aditya-RS09/Texttile_waste_upcycling/pull/16), then the Razorpay follow-up. After each merge, retarget the next PR to `main` and verify that its diff contains only the intended change. A squash merge may require rebasing the follow-up.
2. For a code rollback, revert the affected PR in reverse order. For a deployment rollback, redeploy the previous known-good API and web builds against the same database and volume. These changes introduce no database migration.
3. If Razorpay test checkout has already been used, stop new checkout traffic and compare unconfirmed orders and refund requests against the Razorpay Dashboard before rolling back. Keep the provider configuration available until reconciliation is complete.

## Configure a hosted demo

1. In Railway, use the `backend/` Dockerfile for the API and a MySQL 8 database. Set `DATABASE_URL` to the MySQL connection with the `mysql+pymysql://` scheme. Set a strong `JWT_SECRET` and mount a persistent volume at `/app/uploads`. Set `UPLOAD_DIR=/app/uploads`. The image applies migrations on startup.
2. In Vercel, set the root to `flow/`, use the Vite build, and set `VITE_API_URL` to the HTTPS API origin. Add the HTTPS Vercel origin to the API's `CORS_ORIGINS`. Redeploy the web build after changing its API origin. Open a nested route directly and confirm `/api/health` reports `db: ok`.
3. Seed a dedicated test database with `python -m scripts.seed` if it is empty. Use the shared demo passwords only for the local rehearsal. Before sharing a hosted URL, set unique passwords for all seeded accounts or use a separately provisioned database. Upload a lot, restart the API, and check the original image and thumbnail from the website.

[Railway volumes](https://docs.railway.com/volumes/reference) · [Vite on Vercel](https://vercel.com/docs/frameworks/frontend/vite)

## Enable Razorpay test checkout

Aditya configures the provider account. Add these together to the API host's environment.

| Setting | Value |
|---|---|
| `RAZORPAY_KEY_ID` | The test-mode public key ID beginning with `rzp_test_` |
| `RAZORPAY_KEY_SECRET` | The matching test-mode secret |
| `RAZORPAY_WEBHOOK_SECRET` | The secret used for this webhook in the Razorpay Dashboard |

1. In the dashboard, enable automatic capture and add `https://<api-host>/api/payments/webhook`. Subscribe to `payment.authorized`, `payment.captured`, `order.paid`, and `payment.failed`.
2. Use a fresh test lot to place an order, dismiss and reopen Checkout once, then pay with Razorpay's test checkout. Check **Payment received** in the web app, **captured** in the dashboard, a successful webhook delivery, and one paid event on the order. Check a failed payment path and an admin refund before pickup. Save order references and outcomes for the report.
3. For the offline demo, leave all three settings empty in the local environment. Cancel any unpaid simulated order before trying the same lot on the keyed environment, or let its hold expire. OpenAI is separate. After adding an approved `OPENAI_API_KEY` and model, post a sample photo and verify the draft shows the AI source.

[Razorpay test checkout](https://razorpay.com/docs/payments/payment-gateway/web-integration/standard/integration-steps) · [Capture settings](https://razorpay.com/docs/payments/payments/capture-settings)

## Android, report and viva

- Build from `mobile/` with `flutter build apk --dart-define=API_BASE_URL=https://<api-host>`. Install the APK on an Android phone, sign in as a seller, take a photo in the app, and publish the lot. Confirm that the website shows it under the same account and can replace its photo. Time the posting flow end to end.
- Run the [viva walkthrough](demo-script.md) with seller, buyer and admin accounts. Record browser timings for Dashboard, Browse and Listing Detail. Collect the retained-description rate over 50 real AI drafts and record whether five classmates complete a task unaided. Report the measurements and sample sizes.
- Local reference from 2026-12-02. Playwright measured median navigation to visible listing content over three runs on the laptop with the local development server. Buyer Dashboard took 67 ms, Browse took 52 ms, and Listing Detail took 51 ms. The Flutter integration test recorded 246 ms of API time for posting with the rule-based draft. Repeat these checks on the hosted site and time the full camera flow separately.
- Update the PPT with the [current architecture diagram](architecture.md). Add the six references listed in [review notes item D1](REVIEW_NOTES.md#d-ppt-and-report-content), cite the competitor comparison, and state the whole-lot rule, 5% fee and simulated logistics and payouts. Confirm how the panel will access the private repository.
- Supply a source, year and unit for each fibre-specific CO₂ factor and new-fabric price before entering either value in `reference_prices`. Report measured kilograms diverted while those estimates are pending. Leave historical impact records intact unless the team approves a separate recalculation.
