import streamlit as st
import requests
import pandas as pd
import re
import time
from io import BytesIO
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

# PAGE SETTINGS - MUST COME FIRST

st.set_page_config(
    page_title="GRO CAPITAL | Business Leads",
    page_icon="💼",
    layout="wide"
)

# PREMIUM WEBSITE DESIGN

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Montserrat:wght@400;500;600;700;800&display=swap');
html, body, [class*="css"] {
    font-family: 'Montserrat', sans-serif;
}

.stApp {
    background: linear-gradient(
        135deg,
        #edf4ff,
        #f7fbff,
        #e5f7f5
    );
}

.block-container {
    padding-top: 2rem;
    max-width: 1450px;
}

h1 {
    color: #102a50 !important;
    font-weight: 800 !important;
}

h2, h3 {
    color: #17466b !important;
    font-weight: 700 !important;
}

div[data-baseweb="input"] {
    background: #e7f0ff !important;
    border: 1.5px solid #91b6e9 !important;
    border-radius: 12px !important;
}

div[data-baseweb="select"] > div {
    background: #e1f5f0 !important;
    border: 1.5px solid #83c8b5 !important;
    border-radius: 12px !important;
}

.stButton > button {
    background: linear-gradient(
        100deg, #174b80, #087e83
    ) !important;
    color: white !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
    min-height: 48px;
}

.stDownloadButton > button {
    background: #13846e !important;
    color: white !important;
    border-radius: 12px !important;
    font-weight: 700 !important;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #c9dfef;
    border-radius: 14px;
    padding: 12px;
}

label {
    color: #17466b !important;
    font-weight: 600 !important;
}

section[data-testid="stSidebar"] {
    background: #10254e;
}

section[data-testid="stSidebar"] * {
    color: white !important;
}
/* Reduce City and Category box width */
div[data-testid="stTextInput"] {
    width: 450px !important;
    max-width: 100% !important;
}

div[data-testid="stSelectbox"] {
    width: 450px !important;
    max-width: 100% !important;
}

/* Reduce box height */
div[data-testid="stTextInput"] input {
    height: 38px !important;
}

div[data-testid="stSelectbox"] [data-baseweb="select"] {
    min-height: 38px !important;
}
</style>
""", unsafe_allow_html=True)

# GRO CAPITAL BANNER

st.markdown("""
<style>
.gro-banner h1 {
    color: #FFFFFF !important;
    font-size: 32px !important;
    font-weight: 800 !important;
    letter-spacing: 3px;
}

.gro-banner h3 {
    color: #FFD778 !important;
    font-size: 20px !important;
    font-weight: 700 !important;
}

.gro-banner p {
    color: #FFFFFF !important;
    font-size: 13px !important;
}
</style>

<div class="gro-banner" style="
background:linear-gradient(120deg,#102A43,#087F68);
padding:18px 12px;
border-radius:16px;
text-align:center;
border-bottom:5px solid #C9A75C;
">
<h1>GRO CAPITAL</h1>
<h3>Business Loan Lead Generator</h3>
<p>Discover Businesses | Connect with Decision Makers</p>
</div>
""", unsafe_allow_html=True)


st.divider()


HEADERS = {
    "User-Agent": "BusinessLeadResearch/1.0"
}

# Find Indian business phone numbers
def find_phones(text):
    pattern = r'(?<!\d)(?:\+91[\s.-]*)?([6-9]\d{9})(?!\d)'
    numbers = set(re.findall(pattern, text))
    return sorted(numbers)


# Find publicly identified business contact persons
def find_person(text):
    roles = [
        "managing director",
        "contact person",
        "business owner",
        "proprietor",
        "founder",
        "director",
        "owner"
    ]

    for role in roles:
        pattern = (
            r'\b' + re.escape(role) +
            r'\s*[:\-]\s*'
            r'([A-Z][a-zA-Z.\'-]+'
            r'(?:\s+[A-Z][a-zA-Z.\'-]+){0,3})'
        )

        match = re.search(pattern, text, re.IGNORECASE)

        if match:
            name = match.group(1).strip()
            if name.lower() not in [
                "not available", "not found", "contact us"
            ]:
                return name

    return "Not Found"


# Check official business website
def check_website(website):

    if not website:
        return [], "Not Found"

    if not website.startswith(("http://", "https://")):
        website = "https://" + website

    try:
        domain = urlparse(website).hostname

        if not domain:
            return [], "Not Found"

        pages = [website]
        all_text = ""

        response = requests.get(
            website,
            headers=HEADERS,
            timeout=12
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")

        all_text += soup.get_text(" ", strip=True)

        for link in soup.find_all("a", href=True):

            label = (
                link.get_text(" ", strip=True) + " " +
                link["href"]
            ).lower()

            if any(word in label for word in [
                "contact", "about", "team", "management"
            ]):

                next_url = urljoin(website, link["href"])

                if urlparse(next_url).hostname == domain:
                    if next_url not in pages:
                        pages.append(next_url)

        for page in pages[1:4]:

            try:
                result = requests.get(
                    page,
                    headers=HEADERS,
                    timeout=10
                )
                result.raise_for_status()

                page_soup = BeautifulSoup(
                    result.text, "html.parser"
                )

                all_text += "\n" + page_soup.get_text(
                    " ", strip=True
                )

                time.sleep(0.5)

            except requests.RequestException:
                continue

        phones = find_phones(all_text)
        person = find_person(all_text)

        return phones, person

    except requests.RequestException:
        return [], "Not Found"


# Location search
def get_location(city):

    response = requests.get(
        "https://nominatim.openstreetmap.org/search",
        params={
            "q": city + ", India",
            "format": "json",
            "limit": 1
        },
        headers=HEADERS,
        timeout=25
    )

    response.raise_for_status()

    results = response.json()

    if not results:
        return None

    return (
        float(results[0]["lat"]),
        float(results[0]["lon"])
    )


# Address formatting
def get_address(tags, city):

    fields = [
        "addr:housenumber",
        "addr:street",
        "addr:suburb",
        "addr:city",
        "addr:district",
        "addr:state"
    ]

    address = [
        tags[key] for key in fields if tags.get(key)
    ]

    return ", ".join(address) if address else city


# Business categories
CATEGORY_FILTERS = {
    "Manufacturing": [
        '["craft"]',
        '["industrial"]'
    ],
    "Wholesale": [
        '["shop"="wholesale"]'
    ],
    "Retail": [
        '["shop"]'
    ],
    "Hotels": [
        '["tourism"="hotel"]'
    ],
    "Restaurants": [
        '["amenity"="restaurant"]'
    ],
    "Offices": [
        '["office"]'
    ],
    "Industrial": [
        '["landuse"="industrial"]'
    ],
    "Vehicle Loan Prospects": [
        '["shop"="car"]',
        '["shop"="truck"]',
        '["shop"="motorcycle"]',
        '["shop"="car_repair"]',
        '["shop"="vehicle"]',
        '["amenity"="car_rental"]',
        '["amenity"="bus_station"]',
        '["office"="logistics"]'
    ],
    "Private Limited Companies": [""],
    "LLP Firms": [""]
}

# Search businesses
def search_businesses(city, category, radius):

    location = get_location(city)

    if not location:
        return []

    lat, lon = location
    distance = radius * 1000

    filters = CATEGORY_FILTERS.get(
        category, ['']
    )

    selectors = []

    for element in ["node", "way", "relation"]:

        for item_filter in filters:

            selectors.append(
                f'{element}(around:{distance},'
                f'{lat},{lon})["name"]{item_filter};'
            )

    query = (
        "[out:json][timeout:120];"
        "(" + "".join(selectors) + ");"
        "out center tags;"
    )

    response = requests.post(
        "https://overpass-api.de/api/interpreter",
        data={"data": query},
        headers=HEADERS,
        timeout=150
    )

    response.raise_for_status()

    return response.json().get("elements", [])


# Session storage
if "leads" not in st.session_state:
    st.session_state.leads = []


# User inputs
city = st.text_input(
    "Enter City / District",
    placeholder="Example: Vijayawada"
)

category = st.selectbox(
    "Business Category",
    [
        "All Businesses",
        "Manufacturing",
        "Wholesale",
        "Retail",
        "Hotels",
        "Restaurants",
        "Offices",
        "Industrial",
        "Vehicle Loan Prospects",
        "Private Limited Companies",
        "LLP Firms"
    ]
)
radius = st.slider(
    "Search Radius (KM)",
    5, 200, 25
)


# Search button
if st.button("Search Business Leads", type="primary"):

    if not city.strip():

        st.error("Please enter a city.")

    else:

        try:

            with st.spinner("Searching businesses..."):

                elements = search_businesses(
                    city, category, radius
                )

            leads = []
            seen = set()

            for item in elements:

                tags = item.get("tags", {})

                name = tags.get("name", "").strip()

                if not name:
                    continue

                address = get_address(tags, city)

                unique_key = (
                    name.lower(), address.lower()
                )

                if unique_key in seen:
                    continue

                seen.add(unique_key)

                phone = (
                    tags.get("phone")
                    or tags.get("contact:phone")
                    or tags.get("mobile")
                    or tags.get("contact:mobile")
                    or ""
                )

                website = (
                    tags.get("website")
                    or tags.get("contact:website")
                    or ""
                )

                numbers = find_phones(phone)

                business_category = next(
                    (
                        tags[key]
                        for key in [
                            "shop", "craft", "office",
                            "amenity", "tourism",
                            "landuse"
                        ]
                        if tags.get(key)
                    ),
                    "Business"
                )

                leads.append({
                    "Business Name": name,
                    "Contact Person / Owner": "Not Found",
                    "Mobile Number": ", ".join(numbers),
                    "Address": address,
                    "Category": business_category,
                    "Website": website,
                    "Data Source": "OpenStreetMap"
                })

            st.info(
                f"Found {len(leads)} business listings."
            )

            progress = st.progress(0)

            # Check a maximum of 50 official websites
            checked = 0

            for index, lead in enumerate(leads):

                if lead["Website"] and checked < 50:

                    phones, person = check_website(
                        lead["Website"]
                    )

                    existing = set(
                        lead["Mobile Number"].split(", ")
                    ) if lead["Mobile Number"] else set()

                    combined = existing.union(phones)

                    lead["Mobile Number"] = ", ".join(
                        sorted(combined)
                    )

                    lead["Contact Person / Owner"] = person

                    if phones or person != "Not Found":
                        lead["Data Source"] += (
                            " + Official Website"
                        )

                    checked += 1

                progress.progress(
                    (index + 1) / max(len(leads), 1)
                )

            # Remove duplicates and update existing records
            existing = {
                (
                    row["Business Name"].lower(),
                    row["Address"].lower()
                ): row
                for row in st.session_state.leads
            }

            added = 0

            for lead in leads:

                key = (
                    lead["Business Name"].lower(),
                    lead["Address"].lower()
                )

                if key not in existing:
                    st.session_state.leads.append(lead)
                    existing[key] = lead
                    added += 1

                else:
                    old = existing[key]

                    if (
                        old["Contact Person / Owner"] == "Not Found"
                        and lead["Contact Person / Owner"] != "Not Found"
                    ):
                        old["Contact Person / Owner"] = (
                            lead["Contact Person / Owner"]
                        )

                    if not old["Mobile Number"] and lead["Mobile Number"]:
                        old["Mobile Number"] = lead["Mobile Number"]

            st.success(
                f"Search completed! Added {added} new businesses."
            )

        except Exception as error:

            st.error(f"Search failed: {error}")

            st.info(
                "Please try again later. "
                "Public data services have usage limits."
            )


# Display results
if st.session_state.leads:

    df = pd.DataFrame(st.session_state.leads)

    st.subheader("Business Lead Results")

    col1, col2, col3 = st.columns(3)

    col1.metric("Total Businesses", len(df))

    col2.metric(
        "Available Phone Numbers",
        (df["Mobile Number"].fillna("") != "").sum()
    )

    col3.metric(
        "Contact Person Names",
        (df["Contact Person / Owner"] != "Not Found").sum()
    )

    st.dataframe(
        df,
        use_container_width=True
    )

    # Excel download
    output = BytesIO()

    with pd.ExcelWriter(
        output, engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="Business Leads"
        )

    st.download_button(
        "Download Business Leads Excel",
        data=output.getvalue(),
        file_name="Business_Leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    if st.button("Clear All Leads"):

        st.session_state.leads = []

        st.rerun()


st.caption(
    "Contact names and phone numbers are included only "
    "when publicly available and found. Missing information "
    "is marked Not Found. Website checks are limited to "
    "the business's own website."
)
