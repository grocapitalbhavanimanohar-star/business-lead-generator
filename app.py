import streamlit as st
import requests
import pandas as pd
import re
import time
from io import BytesIO
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

# ==========================================
# 1. PAGE SETTINGS
# ==========================================

st.set_page_config(
    page_title="GRO CAPITAL | Business Lead Generator",
    page_icon="💼",
    layout="wide"
)

# ==========================================
# 2. PREMIUM CORPORATE DESIGN
# ==========================================

st.markdown("""
<style>
@import url(
'https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&display=swap'
);

html, body, [class*="css"] {
    font-family: 'Inter', sans-serif;
}

.stApp {
    background: #EDF3F7;
}

.block-container {
    max-width: 1450px;
    padding-top: 2rem;
}

h1, h2, h3 {
    color: #102A43 !important;
    font-weight: 800 !important;
}

p, label {
    color: #29465B;
}

section[data-testid="stSidebar"] {
    background: #102A43;
}

section[data-testid="stSidebar"] * {
    color: white !important;
}

div[data-baseweb="input"] {
    background: white !important;
    border: 1.5px solid #A9C4D3 !important;
    border-radius: 10px !important;
}

div[data-baseweb="select"] > div {
    background: #E4F5EF !important;
    border: 1.5px solid #36B58A !important;
    border-radius: 10px !important;
}

.stButton > button {
    background: linear-gradient(
        100deg, #102A43, #167C70
    ) !important;
    color: white !important;
    border: 1px solid #C9A75C !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    min-height: 46px;
}

.stDownloadButton > button {
    background: #168568 !important;
    color: white !important;
    border-radius: 10px !important;
    font-weight: 700 !important;
    min-height: 44px;
}

div[data-testid="stMetric"] {
    background: white;
    border: 1px solid #D3E0E8;
    border-left: 5px solid #36B58A;
    border-radius: 12px;
    padding: 18px;
    box-shadow: 0 3px 12px #102A4310;
}

div[data-testid="stDataFrame"] {
    border: 1px solid #B9CDD9;
    border-radius: 12px;
}

hr {
    border-color: #C9A75C;
}
</style>
""", unsafe_allow_html=True)

# ==========================================
# 3. COMPANY HEADER
# ==========================================

col1, col2 = st.columns([1, 4])

with col1:
    st.image(
        "gro_capital_logo.jpg",
        use_container_width=True
    )

with col2:
    st.markdown("""
    <h1 style="color:#102A43;">GRO CAPITAL</h1>
    <h3 style="color:#167C70;">
    Business Loan Lead Generator
    </h3>
    <p style="color:#526B7C;">
    Discover businesses • Connect with decision makers
    • Build lending opportunities
    </p>
    """, unsafe_allow_html=True)

st.divider()

st.caption(
    "Professional Business Research & Lead Management"
)

HEADERS = {
    "User-Agent": "GROCapitalBusinessResearch/2.0"
}

# ==========================================
# 4. BUSINESS CATEGORIES
# ==========================================

CATEGORY_FILTERS = {
    "All Businesses": [""],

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
        '["office"="logistics"]'
    ],

    "Private Limited Companies": [""],

    "LLP Firms": [""]
}

# ==========================================
# 5. PHONE NUMBER EXTRACTION
# ==========================================

def find_phones(text):

    if not text:
        return []

    pattern = (
        r'(?<!\d)(?:\+91[\s.-]*)?'
        r'([6-9]\d{9})(?!\d)'
    )

    numbers = set(
        re.findall(pattern, str(text))
    )

    return sorted(numbers)


def find_office_numbers(text):

    if not text:
        return []

    pattern = (
        r'(?<!\d)(?:\+91[\s.-]*)?'
        r'([0-5]\d{1,4}[\s.-]*\d{5,8})(?!\d)'
    )

    return sorted(set(
        re.findall(pattern, str(text))
    ))


# ==========================================
# 6. CONTACT PERSON EXTRACTION
# ==========================================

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

        match = re.search(
            pattern, text, re.IGNORECASE
        )

        if match:
            name = match.group(1).strip()

            if name.lower() not in [
                "not available",
                "not found",
                "contact us"
            ]:
                return name

    return "Not Found"


# ==========================================
# 7. OFFICIAL WEBSITE CHECK
# ==========================================

def check_website(website):

    details = {
        "mobile": [],
        "office": [],
        "person": "Not Found"
    }

    if not website:
        return details

    if not website.startswith(
        ("http://", "https://")
    ):
        website = "https://" + website

    try:

        domain = urlparse(website).hostname

        if not domain:
            return details

        pages = [website]

        response = requests.get(
            website,
            headers=HEADERS,
            timeout=12
        )

        response.raise_for_status()

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        all_text = soup.get_text(" ", strip=True)

        for link in soup.find_all("a", href=True):

            label = (
                link.get_text(" ", strip=True)
                + " " + link["href"]
            ).lower()

            if any(word in label for word in [
                "contact", "about",
                "team", "management"
            ]):

                next_url = urljoin(
                    website, link["href"]
                )

                if (
                    urlparse(next_url).hostname == domain
                    and next_url not in pages
                ):
                    pages.append(next_url)

            href = link["href"]

            if href.lower().startswith("tel:"):

                number = href[4:].strip()

                mobile = find_phones(number)

                if mobile:
                    details["mobile"].extend(mobile)

                elif number:
                    details["office"].append(number)

        for page in pages[1:4]:

            try:

                result = requests.get(
                    page,
                    headers=HEADERS,
                    timeout=10
                )

                result.raise_for_status()

                page_soup = BeautifulSoup(
                    result.text,
                    "html.parser"
                )

                all_text += " " + page_soup.get_text(
                    " ", strip=True
                )

                time.sleep(0.4)

            except requests.RequestException:
                continue

        details["mobile"].extend(
            find_phones(all_text)
        )

        details["office"].extend(
            find_office_numbers(all_text)
        )

        details["mobile"] = sorted(
            set(details["mobile"])
        )

        details["office"] = sorted(
            set(details["office"])
        )

        details["person"] = find_person(all_text)

        return details

    except requests.RequestException:
        return details


# ==========================================
# 8. LOCATION SEARCH
# ==========================================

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


# ==========================================
# 9. ADDRESS FORMATTING
# ==========================================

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
        tags[key]
        for key in fields
        if tags.get(key)
    ]

    return ", ".join(address) if address else city


# ==========================================
# 10. REGISTRATION TYPE
# ==========================================

def get_registration_type(name, tags):

    text = (
        name + " " +
        tags.get("description", "")
    ).lower()

    if any(term in text for term in [
        "private limited",
        "pvt ltd",
        "pvt. ltd"
    ]):
        return "Pvt Ltd - Registration unconfirmed"

    if any(term in text for term in [
        "limited liability partnership",
        " llp",
        "llp "
    ]):
        return "LLP - Registration unconfirmed"

    return "Not confirmed"


# ==========================================
# 11. BUSINESS SEARCH
# ==========================================

def search_businesses(city, category, radius):

    location = get_location(city)

    if not location:
        return []

    lat, lon = location

    distance = radius * 1000

    filters = CATEGORY_FILTERS.get(
        category, [""]
    )

    selectors = []

    for element in [
        "node", "way", "relation"
    ]:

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

    elements = response.json().get(
        "elements", []
    )

    if category == "Private Limited Companies":

        elements = [
            item for item in elements
            if get_registration_type(
                item.get("tags", {}).get("name", ""),
                item.get("tags", {})
            ).startswith("Pvt Ltd")
        ]

    elif category == "LLP Firms":

        elements = [
            item for item in elements
            if get_registration_type(
                item.get("tags", {}).get("name", ""),
                item.get("tags", {})
            ).startswith("LLP")
        ]

    return elements


# ==========================================
# 12. SESSION STORAGE
# ==========================================

if "leads" not in st.session_state:
    st.session_state.leads = []


# ==========================================
# 13. SEARCH INPUTS
# ==========================================

st.subheader("Business Search")

city = st.text_input(
    "Enter City / District",
    placeholder="Example: Vijayawada"
)

category = st.selectbox(
    "Select Business Category",
    list(CATEGORY_FILTERS.keys())
)

radius = st.slider(
    "Search Radius (KM)",
    5, 200, 25
)

st.info(
    "Search for businesses and publicly available "
    "business contact details."
)

# ==========================================
# 14. SEARCH PROCESS
# ==========================================

if st.button(
    "SEARCH BUSINESS LEADS",
    type="primary",
    use_container_width=True
):

    if not city.strip():

        st.error("Please enter a city.")

    else:

        try:

            with st.spinner(
                "Searching business listings..."
            ):

                elements = search_businesses(
                    city, category, radius
                )

            leads = []
            seen = set()

            for item in elements:

                tags = item.get("tags", {})

                name = tags.get(
                    "name", ""
                ).strip()

                if not name:
                    continue

                address = get_address(
                    tags, city
                )

                key = (
                    name.lower(),
                    address.lower()
                )

                if key in seen:
                    continue

                seen.add(key)

                phone = (
                    tags.get("phone")
                    or tags.get("contact:phone")
                    or ""
                )

                mobile = (
                    tags.get("mobile")
                    or tags.get("contact:mobile")
                    or ""
                )

                website = (
                    tags.get("website")
                    or tags.get("contact:website")
                    or ""
                )

                mobile_numbers = find_phones(
                    mobile + " " + phone
                )

                office_numbers = []

                if phone:
                    office_numbers = (
                        find_office_numbers(phone)
                    )

                business_category = next(
                    (
                        tags[key]
                        for key in [
                            "shop",
                            "craft",
                            "office",
                            "amenity",
                            "tourism",
                            "landuse",
                            "industrial"
                        ]
                        if tags.get(key)
                    ),
                    category
                )

                registration = get_registration_type(
                    name, tags
                )

                business_type = (
                    "Registered-type name"
                    if registration.startswith(
                        ("Pvt Ltd", "LLP")
                    )
                    else "Registration not confirmed"
                )

                leads.append({

                    "Business Name": name,

                    "Owner / Contact Person Name":
                        "Not Found",

                    "Direct Business Mobile Number":
                        ", ".join(mobile_numbers),

                    "Office Contact Number":
                        ", ".join(office_numbers),

                    "Business Address": address,

                    "Website": website,

                    "Number Source":
                        "OpenStreetMap"
                        if phone or mobile
                        else "Not publicly listed",

                    "Verification Status":
                        "Not independently verified",

                    "Annual Turnover":
                        "Not publicly available",

                    "Business Type": business_type,

                    "Registration Type": registration

                })

            st.info(
                f"Found {len(leads)} business listings. "
                "Checking available official websites..."
            )

            progress = st.progress(0)

            checked = 0

            for index, lead in enumerate(leads):

                if (
                    lead["Website"]
                    and checked < 50
                ):

                    details = check_website(
                        lead["Website"]
                    )

                    old_mobile = (
                        lead["Direct Business Mobile Number"]
                    )

                    old_office = (
                        lead["Office Contact Number"]
                    )

                    mobiles = set(
                        old_mobile.split(", ")
                        if old_mobile else []
                    )

                    offices = set(
                        old_office.split(", ")
                        if old_office else []
                    )

                    mobiles.update(
                        details["mobile"]
                    )

                    offices.update(
                        details["office"]
                    )

                    lead["Direct Business Mobile Number"] = (
                        ", ".join(sorted(mobiles))
                    )

                    lead["Office Contact Number"] = (
                        ", ".join(sorted(offices))
                    )

                    lead["Owner / Contact Person Name"] = (
                        details["person"]
                    )

                    if details["mobile"] or details["office"]:
                        lead["Number Source"] = (
                            "OpenStreetMap + Official Website"
                            if lead["Number Source"] == "OpenStreetMap"
                            else "Official Website"
                        )

                    checked += 1

                if lead["Direct Business Mobile Number"] or lead["Office Contact Number"]:
                    lead["Verification Status"] = (
                        "Publicly listed - Not independently verified"
                    )
                else:
                    lead["Verification Status"] = (
                        "Number not publicly available"
                    )

                progress.progress(
                    (index + 1) / max(len(leads), 1)
                )

            # Update existing leads without duplicates

            existing = {
                (
                    row["Business Name"].lower(),
                    row["Business Address"].lower()
                ): row
                for row in st.session_state.leads
            }

            added = 0

            for lead in leads:

                key = (
                    lead["Business Name"].lower(),
                    lead["Business Address"].lower()
                )

                if key not in existing:

                    st.session_state.leads.append(
                        lead
                    )

                    existing[key] = lead

                    added += 1

                else:

                    old = existing[key]

                    for field in [
                        "Owner / Contact Person Name",
                        "Direct Business Mobile Number",
                        "Office Contact Number",
                        "Website",
                        "Number Source",
                        "Verification Status"
                    ]:

                        new_value = lead[field]

                        if new_value and new_value not in [
                            "Not Found",
                            "Not publicly listed",
                            "Not independently verified"
                        ]:

                            old[field] = new_value

            st.success(
                f"Search completed! Added {added} new businesses."
            )

        except Exception as error:

            st.error(
                "Search failed. Please try again later."
            )

            st.caption(str(error))


# ==========================================
# 15. RESULTS DASHBOARD
# ==========================================

if st.session_state.leads:

    df = pd.DataFrame(
        st.session_state.leads
    )

    st.divider()

    st.subheader("GRO CAPITAL Business Lead Database")

    col1, col2, col3 = st.columns(3)

    col1.metric(
        "Total Businesses",
        len(df)
    )

    col2.metric(
        "Mobile Numbers",
        (
            df["Direct Business Mobile Number"]
            .fillna("").ne("").sum()
        )
    )

    col3.metric(
        "Contact Persons",
        (
            df["Owner / Contact Person Name"]
            .ne("Not Found").sum()
        )
    )

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

# ======================================
    # 16. EXCEL DOWNLOAD
    # ======================================

    output = BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="GRO CAPITAL Leads"
        )

    st.download_button(
        "DOWNLOAD BUSINESS LEADS EXCEL",
        data=output.getvalue(),
        file_name="GRO_CAPITAL_Business_Leads.xlsx",
        mime=(
            "application/vnd.openxmlformats-officedocument."
            "spreadsheetml.sheet"
        ),
        use_container_width=True
    )

# ==========================================
# 18. FOOTER
# ==========================================

st.divider()

st.markdown("""
<div style="
text-align:center;
padding:20px;
background:#102A43;
border-radius:12px;
color:white;
">
<h3 style="color:#36B58A !important;">
GRO CAPITAL
</h3>
<p style="color:white;">
Business Loan Lead Management System
</p>
<small style="color:#C9A75C;">
Professional Business Research
</small>
</div>
""", unsafe_allow_html=True)
