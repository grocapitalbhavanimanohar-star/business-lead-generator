# Business Loan Lead Generator (personal trial)

## Included
- Search public business listings by location and category using Google Places API (New).
- Optional public phone-number lookup.
- Remove duplicate place IDs.
- Export results to Excel.

## Important limitations
- Google Places does not provide verified annual turnover. The turnover range is a screening preference only, not a verified filter.
- Phone-number lookups may incur higher API charges. Keep the checkbox off until you have reviewed Google pricing.
- Do not upload customer financial statements or confidential office/customer data.
- Contact businesses only in accordance with applicable privacy, telemarketing and consent rules.

## Deploy online
1. Create/sign in to GitHub.
2. Create a new repository named `business-lead-generator`.
3. Upload `app.py` and `requirements.txt`.
4. Open https://share.streamlit.io/ and sign in.
5. Choose **Create app**, select the repository, branch `main`, and file `app.py`, then deploy.
6. In Google Cloud, enable **Places API (New)** and create an API key. Restrict the key to Places API (New), set budget alerts/quotas, and review pricing before enabling billing.
7. Enter the API key in the app's sidebar when you use it. Do not put the key in GitHub or share it.

Streamlit Community Cloud deployment requires a GitHub repository. See:
https://docs.streamlit.io/deploy/streamlit-community-cloud/deploy-your-app

Google Places API pricing:
https://developers.google.com/maps/billing-and-pricing/pricing-india
