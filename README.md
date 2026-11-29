# Canon KSA price monitor (AMT vs Jarir, AbdulWahed)

## Setup
1. Create a private GitHub repo and upload these files (keep the .github folder).
2. Share the sheet "Canon KSA Price Comparison" with your service account email as Editor.
3. Add repo secrets: ZENROWS_API_KEY, GOOGLE_SERVICE_ACCOUNT_JSON,
   SHEET_ID = 1wk7uj0NiA10PQ7CE3TXFAekOg2TktBku6fJO6jIC_1g
4. Actions > Daily Canon KSA Price Check > Run workflow.
5. Check the "Canon" tab: one row per product, then price, availability and link for AMT, Jarir and AbdulWahed. The update time is a note on cell A1.
6. In n8n: run "Canon Price Alert - Daily Gmail Draft" once, add recipients, then publish.

## Notes
- Not yet tested against the live sites. AMT page selectors are the main risk.
- AbdulWahed: tries category 1321 (mirrorless); searches "canon" only if that returns nothing.
- If AMT returns nothing, the sheet is left untouched. If a competitor returns nothing, the run fails (red).

## Match checks
- A link is filled only when model, lens version, kit and colour agree with the listing data and the product page (headline and product text, never the URL).
- Anything unproven or contradictory is left empty; the run log lists the reason (`Rejected` = the page showed a different product).
- Our duplicate listings are merged into one row.
- Below the AMT rows, a titled section lists competitor cameras that are none of our products (AMT columns empty). Listings that could still be ours are left out.
- After matching, a validation step removes links whose model or lens differs, and any link shared by two rows.
- When a listing name gives no lens (and does not say body), the lens is read from the page headline.
- `overrides.py` holds pairs checked by hand on 2026-11-29: `CONFIRMED` (accept), `HOLD` (never accept until the page is fixed), `NOTES` (linked, noted in the run log) and `OUR_LENS`. Remove an entry once the store or AMT page is fixed.
- Each run prints a report: duplicate links, model/lens mismatches left empty, and price gaps above 30%.
- Tests: `python test_matcher.py && python test_audit.py && python test_overrides.py`
