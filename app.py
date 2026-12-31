import streamlit as st
import requests
import pandas as pd
import io

st.set_page_config(page_title="Business Lead Generator", page_icon="📊", layout="wide")

st.title("📊 Business Lead Generator")
st.caption("Find publicly listed business information")

HEADERS = {
    "User-Agent": "OfficeBusinessLeadGenerator/1.0 (business research app)"
}

CATEGORIES = {
    "All Business Types": [
        'nwr["name"]["shop"]',
        'nwr["name"]["office"]',
        'nwr["name"]["craft"]',
        'nwr["name"]["industrial"]',
        'nwr["name"]["wholesale"]',
        'nwr["name"]["amenity"~"bank|hospital|clinic|pharmacy|restaurant"]',
        'nwr["name"]["tourism"~"hotel|guest_house"]'
    ],
    "Retail Shops": ['nwr["name"]["shop"]'],
    "Manufacturers": [
        'nwr["name"]["industrial"]',
        'nwr["name"]["craft"]',
        'nwr["name"]["man_made"="works"]'
    ],
    "Wholesalers": ['nwr["name"]["wholesale"]'],
    "Hospitals": ['nwr["name"]["amenity"="hospital"]'],
    "Banks": ['nwr["name"]["amenity"="bank"]'],
    "Pharmacies": ['nwr["name"]["amenity"="pharmacy"]'],
    "Hotels": ['nwr["name"]["tourism"="hotel"]'],
    "Restaurants": ['nwr["name"]["amenity"="restaurant"]'],
    "Offices": ['nwr["name"]["office"]']
}

@st.cache_data(ttl=21600)
def find_city(city):
    url = "https://nominatim.openstreetmap.org/search"
    response = requests.get(
        url,
        params={"q": city, "format": "jsonv2", "limit": 1},
        headers=HEADERS,
        timeout=20
    )
    response.raise_for_status()
    data = response.json()
    if not data:
        return None
    return float(data[0]["lat"]), float(data[0]["lon"])

@st.cache_data(ttl=3600)
def get_businesses(lat, lon, category, radius):
    selectors = CATEGORIES[category]
    query = (
        '[out:json][timeout:45];('
        + "".join(
            f'{s}(around:{radius * 1000},{lat},{lon});'
            for s in selectors
        )
        + ');out center tags 100;'
    )

    response = requests.post(
        "https://overpass.private.coffee/api/interpreter",
        data={"data": query},
        headers=HEADERS,
        timeout=60
    )
    response.raise_for_status()
    return response.json().get("elements", [])

def make_rows(elements):
    rows = []
    seen = set()

    for item in elements:
        tags = item.get("tags", {})
        name = tags.get("name", "").strip()

        if not name:
            continue

        phone = (
            tags.get("phone")
            or tags.get("contact:phone")
            or tags.get("mobile")
            or tags.get("contact:mobile")
            or tags.get("contact:whatsapp")
            or tags.get("whatsapp")
            or ""
        )

        website = (
            tags.get("website")
            or tags.get("contact:website")
            or ""
        )

        address_parts = [
            tags.get("addr:housenumber", ""),
            tags.get("addr:street", ""),
            tags.get("addr:suburb", ""),
            tags.get("addr:city", ""),
            tags.get("addr:district", ""),
            tags.get("addr:state", ""),
            tags.get("addr:postcode", "")
        ]

        address = ", ".join(
            x for x in address_parts if x
        )

        turnover = (
            tags.get("annual_turnover")
            or tags.get("turnover")
            or "Not publicly listed"
        )

        location = address or "Address not available"

        key = (name.lower(), phone.lower(), location.lower())

        if key in seen:
            continue

        seen.add(key)

        rows.append({
            "Business Name": name,
            "Phone Number": phone or "Not available",
            "Phone Status": "Available" if phone else "Not available",
            "Annual Turnover": turnover,
            "Location": location,
            "Website": website or "Not available"
        })

    return rows

city = st.text_input("Enter City", placeholder="Example: Vijayawada")
category = st.selectbox("Business Category", list(CATEGORIES.keys()))
radius = st.selectbox("Search Radius", [5, 10, 15], index=1)

if st.button("Search Business Leads", type="primary"):
    if not city.strip():
        st.warning("Please enter a city.")
    else:
        try:
            with st.spinner("Searching business information..."):
                location = find_city(city.strip())

                if not location:
                    st.error("City not found. Please check the spelling.")
                else:
                    lat, lon = location
                    elements = get_businesses(
                        lat, lon, category, radius
                    )
                    rows = make_rows(elements)

                    if rows:
                        df = pd.DataFrame(rows)
                        st.session_state["leads"] = df
                        st.success(f"Found {len(df)} businesses.")
                    else:
                        st.session_state["leads"] = pd.DataFrame()
                        st.warning("No matching businesses found.")

        except requests.exceptions.RequestException as e:
            st.error("Search service is temporarily unavailable. Please try later.")
        except Exception as e:
            st.error(f"Something went wrong: {e}")

if "leads" in st.session_state and not st.session_state["leads"].empty:
    df = st.session_state["leads"]
    st.subheader("Business Leads")
    st.dataframe(df, use_container_width=True)

    output = io.BytesIO()
    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name="Business Leads")

    st.download_button(
        "Download Excel File",
        data=output.getvalue(),
        file_name="Business_Leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

st.divider()
st.caption("Data © OpenStreetMap contributors | Publicly listed information only")
