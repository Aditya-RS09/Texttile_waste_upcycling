# Razorpay capture confirmation

2026-12-02 · GPT-6

- Checkout verification uses the stored gateway order ID and checks the provider's payment ID, amount, currency and capture status. The order API rechecks a known authorization if a browser leaves Checkout before the webhook arrives.
- Payment callbacks, webhook replays, cancel and refund actions share the database lock order. Checkout offers a bounded refresh for pending capture and resumes the buyer's existing reservation. An expired hold can still be fulfilled when the lot is available. A late capture for an unavailable lot goes to admin refund.
- Verification on a disposable database covered 148 backend tests and 30 API demo checks. A separate MySQL concurrency test verified one reservation, one paid event and one seller payment notification. Playwright with mocked Checkout and provider responses verified failure and dismissal, retry, pending confirmation and paid after capture. A provider-account run remains in the release checklist.
- Roll back with a PR revert before enabling checkout. After test checkout is enabled, stop new checkout and reconcile unsettled captures and refunds with the provider before moving back to an older build.
