import streamlit as st
import requests
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="Business Loan Lead Generator", page_icon="📊", layout="wide")

st.title("📊 Business Loan Lead Generator")
st.caption("Personal-use trial • Public business listings • Export to Excel")

st.warning(
    "This tool finds publicly listed business information. Google Places does not provide "
    "reliable annual turnover figures. Turnover must be verified separately; do not treat "
    "an estimated or selected turnover range as confirmed."
)

with st.sidebar:
    st.header("Search settings")
    api_key = st.text_input("Google Maps Platform API key", type="password",
                            help="Paste your own API key. Do not share it with anyone.")
    st.caption("API usage may incur charges. Set billing limits and API restrictions in Google Cloud.")
    fetch_phones = st.checkbox(
        "Fetch publicly listed phone numbers",
        value=False,
        help="Phone-number lookups may use a higher-priced Google Places data field."
    )

col1, col2 = st.columns(2)
with col1:
    location = st.text_input("Location", placeholder="e.g. Vijayawada, Andhra Pradesh")
    category = st.selectbox(
        "Business category",
        ["All businesses", "Manufacturing", "Wholesale and trading", "Retail shops",
         "Transport and logistics", "Hotels and restaurants", "Construction",
         "Automobile businesses", "Other businesses"]
    )
with col2:
    turnover_range = st.selectbox(
        "Target annual turnover (screening preference)",
        ["Any / not specified", "₹10 lakh – ₹50 lakh", "₹50 lakh – ₹5 crore",
         "₹5 crore – ₹25 crore", "Above ₹25 crore"]
    )
    max_results = st.slider("Maximum results to request", 5, 20, 10)

category_terms = {
    "All businesses": "businesses",
    "Manufacturing": "manufacturers",
    "Wholesale and trading": "wholesale and trading companies",
    "Retail shops": "retail shops",
    "Transport and logistics": "transport and logistics companies",
    "Hotels and restaurants": "hotels and restaurants",
    "Construction": "construction companies",
    "Automobile businesses": "automobile businesses",
    "Other businesses": "businesses"
}

def get_places(api_key, query, limit, include_phone):
    url = "https://places.googleapis.com/v1/places:searchText"
    headers = {
        "Content-Type": "application/json",
        "X-Goog-Api-Key": api_key,
        "X-Goog-FieldMask": "places.id,places.displayName,places.formattedAddress,places.types"
    }
    if include_phone:
        # Phone details are fetched separately because they may be billed at a higher tier.
        pass
    response = requests.post(
        url, headers=headers,
        json={"textQuery": query, "pageSize": min(limit, 20), "languageCode": "en"}
        , timeout=30
    )
    if response.status_code != 200:
        raise RuntimeError(f"Google Places API error {response.status_code}: {response.text[:500]}")
    places = response.json().get("places", [])
    rows = []
    for place in places[:limit]:
        name = place.get("displayName", {}).get("text", "")
        row = {
            "Company name": name,
            "Phone number": "Not fetched",
            "Business address": place.get("formattedAddress", ""),
            "Business category": ", ".join(place.get("types", [])[:4]),
            "Website": "",
            "Annual turnover": "Not publicly verified",
            "Turnover screening preference": turnover_range,
            "Source": "Google Places",
            "Place ID": place.get("id", "")
        }
        if include_phone and place.get("id"):
            detail_url = f"https://places.googleapis.com/v1/{place['id']}"
            detail_headers = {
                "X-Goog-Api-Key": api_key,
                "X-Goog-FieldMask": "nationalPhoneNumber,internationalPhoneNumber,websiteUri"
            }
            detail = requests.get(detail_url, headers=detail_headers, timeout=30)
            if detail.status_code == 200:
                d = detail.json()
                row["Phone number"] = d.get("nationalPhoneNumber") or d.get("internationalPhoneNumber") or "Not listed"
                row["Website"] = d.get("websiteUri", "")
            else:
                row["Phone number"] = "Lookup unavailable"
        rows.append(row)
    return rows

if st.button("🔎 Generate business leads", type="primary", use_container_width=True):
    if not location.strip():
        st.error("Please enter a location.")
    elif not api_key.strip():
        st.error("Please enter your Google Maps Platform API key in the sidebar.")
    else:
        search_query = f"{category_terms[category]} in {location.strip()}"
        with st.spinner("Searching public business listings..."):
            try:
                st.session_state["leads"] = get_places(api_key.strip(), search_query, max_results, fetch_phones)
                st.session_state["search_location"] = location.strip()
            except Exception as e:
                st.error(str(e))
                st.info("Check that Places API (New) is enabled and your API key is valid.")

if "leads" in st.session_state and st.session_state["leads"]:
    df = pd.DataFrame(st.session_state["leads"]).drop_duplicates(
        subset=["Place ID"], keep="first"
    )
    st.subheader(f"Search results — {len(df)} businesses")
    st.dataframe(df.drop(columns=["Place ID"]), use_container_width=True, hide_index=True)
    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.drop(columns=["Place ID"]).to_excel(writer, index=False, sheet_name="Business Leads")
    st.download_button(
        "⬇️ Download Excel",
        data=output.getvalue(),
        file_name="business_loan_leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        use_container_width=True
    )
    st.caption("Confirm each business and its contact details before calling. Public listings may be incomplete or outdated.")
elif "leads" in st.session_state:
    st.info("No matching listings were returned. Try a nearby location or broader category.")

st.divider()
st.caption("This is a lead-discovery aid, not a credit bureau or verified turnover database. Use contact details lawfully and respect opt-outs.")
