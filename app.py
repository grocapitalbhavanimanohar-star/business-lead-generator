import streamlit as st
import requests
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="Business Lead Generator", layout="wide")

st.title("Business Loan Lead Generator")
st.caption("Find business contacts by location using OpenStreetMap data.")

city = st.text_input("Enter City / District", placeholder="Example: Vijayawada")
category = st.selectbox(
    "Business Category",
    ["All Businesses", "Manufacturing", "Wholesale", "Retail",
     "Hotels", "Restaurants", "Offices", "Industrial"]
)
radius = st.slider("Search Radius (KM)", 5, 200, 25)

categories = {
    "Manufacturing": ('craft', 'manufacturer'),
    "Wholesale": ('shop', 'wholesale'),
    "Retail": ('shop', None),
    "Hotels": ('tourism', 'hotel'),
    "Restaurants": ('amenity', 'restaurant'),
    "Offices": ('office', None),
    "Industrial": ('landuse', 'industrial')
}

if "leads" not in st.session_state:
    st.session_state.leads = []

if st.button("Search Business Leads", type="primary"):
    if not city.strip():
        st.error("Please enter a city or district.")
    else:
        try:
            with st.spinner("Searching businesses..."):
                geo = requests.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={"q": city + ", India", "format": "json", "limit": 1},
                    headers={"User-Agent": "BusinessLeadGenerator/1.0"},
                    timeout=30
                )
                geo.raise_for_status()
                places = geo.json()

                if not places:
                    st.error("Location not found. Try another city name.")
                else:
                    lat = float(places[0]["lat"])
                    lon = float(places[0]["lon"])
                    distance = radius * 1000

                    filters = ""
                    if category != "All Businesses":
                        key, value = categories[category]
                        if value:
                            filters = f'["{key}"="{value}"]'
                        else:
                            filters = f'["{key}"]'

                    query = f"""
                    [out:json][timeout:120];
                    (
                      node(around:{distance},{lat},{lon})["name"]{filters};
                      way(around:{distance},{lat},{lon})["name"]{filters};
                      relation(around:{distance},{lat},{lon})["name"]{filters};
                    );
                    out center tags;
                    """

                    response = requests.post(
                        "https://overpass-api.de/api/interpreter",
                        data={"data": query},
                        headers={"User-Agent": "BusinessLeadGenerator/1.0"},
                        timeout=150
                    )
                    response.raise_for_status()
                    elements = response.json().get("elements", [])

                    new_leads = []
                    for item in elements:
                        tags = item.get("tags", {})
                        name = tags.get("name", "").strip()
                        if not name:
                            continue

                        phone = (
                            tags.get("phone") or
                            tags.get("contact:phone") or
                            tags.get("mobile") or
                            tags.get("contact:mobile") or
                            "Not Available"
                        )

                        website = (
                            tags.get("website") or
                            tags.get("contact:website") or
                            "Not Available"
                        )

                        address = ", ".join(filter(None, [
                            tags.get("addr:housenumber"),
                            tags.get("addr:street"),
                            tags.get("addr:suburb"),
                            tags.get("addr:city"),
                            tags.get("addr:district"),
                            tags.get("addr:state")
                        ]))

                        turnover = (
                            tags.get("annual_turnover") or
                            tags.get("turnover") or
                            "Not Publicly Available"
                        )

                        new_leads.append({
                            "Business Name": name,
                            "Phone Number": phone,
                            "Turnover": turnover,
                            "Address": address or city,
                            "Website": website,
                            "Category": category,
                            "Data Source": "OpenStreetMap"
                        })

                    existing = {
                        (x["Business Name"].lower(), x["Address"].lower())
                        for x in st.session_state.leads
                    }

                    for lead in new_leads:
                        key = (
                            lead["Business Name"].lower(),
                            lead["Address"].lower()
                        )
                        if key not in existing:
                            st.session_state.leads.append(lead)
                            existing.add(key)

                    st.success(
                        f"Found {len(new_leads)} businesses. "
                        "Duplicate entries were excluded."
                    )

        except Exception as e:
            st.error(f"Search failed: {e}")
            st.info("Please try again later. Public map services have usage limits.")

if st.session_state.leads:
    df = pd.DataFrame(st.session_state.leads)

    st.subheader("Collected Business Leads")
    st.write(f"Total Leads: {len(df)}")

    st.dataframe(df, use_container_width=True)

    output = BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Business Leads")

    st.download_button(
        "Download Leads in Excel",
        data=output.getvalue(),
        file_name="Business_Leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    if st.button("Clear All Leads"):
        st.session_state.leads = []
        st.rerun()

st.caption("Data availability depends on public OpenStreetMap records. "
           "Missing phone numbers and turnover are not invented.")
