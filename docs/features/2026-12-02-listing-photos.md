# Listing photos

2026-12-02 · GPT-6

- Seller post and edit share the upload action. Edit holds the original published image while the seller previews a replacement. Failed saves keep the form and the uploaded replacement available for retry.
- The listing API serializes edits with reservations on MySQL and reuses an existing photo record when a replacement request is retried. Buyer and seller listings use the new thumbnail, and listing detail tries the full photo before its thumbnail. Missing images use the existing swatch.
- Local verification passed on 2026-12-02. The React build and 24 focused API tests passed. Playwright covered invalid files, posting, preview and discard, a failed save and retry with one upload, edit permissions, buyer image refresh and fallback.
- Rollback is a revert of the photo PR. Upload files and response fields use the existing format.
