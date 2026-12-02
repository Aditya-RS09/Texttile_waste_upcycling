# Demo payment checkout

2026-12-02 · GPT-6

- With all three Razorpay settings empty, the buyer can simulate a decline and retry, or complete a payment and open the saved demo receipt. The demo uses the normal order, stock, pickup, delivery and impact records.
- The simulator checks the active reservation under the order lock. It returns the original receipt when a completed payment is repeated and rejects a cancelled or expired hold.
- Playwright verified decline, retry, the saved order and zero Razorpay script requests. All 30 no-key API demo checks passed, including pickup, delivery and impact. Backend tests cover expired and cancelled reservations and verify the simulator stays unavailable with Razorpay configured.
- Roll back by reverting the demo payment change. No new settings or migrations are required.
