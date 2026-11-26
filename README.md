# Canon KSA price monitor (AMT vs Jarir, AbdulWahed)

## Setup
1. Create a private GitHub repo and upload these files (keep the .github folder).
2. Share the sheet "Canon KSA Price Comparison" with your service account email as Editor.
3. Add repo secrets: ZENROWS_API_KEY, GOOGLE_SERVICE_ACCOUNT_JSON,
   SHEET_ID = 1wk7uj0NiA10PQ7CE3TXFAekOg2TktBku6fJO6jIC_1g
4. Actions > Daily Canon KSA Price Check > Run workflow.
5. Check the "Canon" tab matches and the "Unmatched" tab.
6. In n8n: run "Canon Price Alert - Daily Gmail Draft" once, add recipients, then publish.

## Notes
- Not yet tested against the live sites. AMT page selectors are the main risk.
- AbdulWahed: tries category 1321 (mirrorless); searches "canon" only if that returns nothing.
- If AMT returns nothing, the sheet is left untouched. If a competitor returns nothing, the run fails (red).
