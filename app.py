import streamlit as st
import requests
import pandas as pd
import re
import io
import time
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

st.set_page_config(
    page_title="Business Lead Generator",
    page_icon="📊",
    layout="wide"
)

st.title("📊 Business Loan Lead Generator")
st.write("Find business leads and publicly available contact details.")

HEADERS = {
    "User-Agent": "BusinessLeadGenerator/2.0 contact research"
}

OVERPASS = "https://overpass-api.de/api/interpreter"

CATEGORIES = {
    "All Businesses": "",
    "Shops": '["shop"]',
    "Manufacturers": '["industrial"]',
    "Wholesale": '["shop"="wholesale"]',
    "Restaurants": '["amenity"="restaurant"]',
    "Hotels": '["tourism"="hotel"]',
    "Offices": '["office"]',
    "Hospitals": '["amenity"="hospital"]',
    "Banks": '["amenity"="bank"]'
}


def get_mobile(text):
    if not text:
        return ""

    matches = re.findall(
        r'(?<!\d)(?:\+91[\s-]?)?[6-9]\d{9}(?!\d)',
        text
    )

    return matches[0] if matches else ""


def get_owner(text):
    if not text:
        return ""

    pattern = (
        r'(?:Owner|Proprietor|Managing Director|'
        r'Director|Contact Person)\s*[:\-]\s*'
        r'([A-Z][A-Za-z .]{2,60})'
    )

    match = re.search(pattern, text, re.I)

    if match:
        return match.group(1).strip()

    return ""


def website_details(website):

    details = {
        "mobile": "",
        "office": "",
        "owner": ""
    }

    if not website:
        return details

    if not website.startswith("http"):
        website = "https://" + website

    try:
        response = requests.get(
            website,
            headers=HEADERS,
            timeout=12
        )

        soup = BeautifulSoup(
            response.text,
            "html.parser"
        )

        text = soup.get_text(" ", strip=True)

        details["mobile"] = get_mobile(text)
        details["owner"] = get_owner(text)

        # Check publicly displayed telephone links
        for link in soup.find_all("a", href=True):

            href = link["href"]

            if href.lower().startswith("tel:"):

                number = href.replace("tel:", "").strip()

                mobile = get_mobile(number)

                if mobile and not details["mobile"]:
                    details["mobile"] = mobile

                elif not details["office"]:
                    details["office"] = number

        # Check contact and about pages
        pages = []

        for link in soup.find_all("a", href=True):

            href = link["href"].lower()

            if any(word in href for word in [
                "contact", "about", "management"
            ]):

                pages.append(
                    urljoin(website, link["href"])
                )

        domain = urlparse(website).netloc

        for page_url in pages[:3]:

            try:
                if urlparse(page_url).netloc != domain:
                    continue

                page = requests.get(
                    page_url,
                    headers=HEADERS,
                    timeout=8
                )

                page_soup = BeautifulSoup(
                    page.text,
                    "html.parser"
                )

                page_text = page_soup.get_text(
                    " ",
                    strip=True
                )

                if not details["mobile"]:
                    details["mobile"] = get_mobile(page_text)

                if not details["owner"]:
                    details["owner"] = get_owner(page_text)

                if details["mobile"] and details["owner"]:
                    break

            except requests.RequestException:
                continue

        return details

    except requests.RequestException:
        return details


def find_city(city):

    url = "https://nominatim.openstreetmap.org/search"

    response = requests.get(
        url,
        params={
            "q": city,
            "format": "json",
            "limit": 1
        },
        headers=HEADERS,
        timeout=15
    )

    response.raise_for_status()

    data = response.json()

    if not data:
        return None

    return (
        float(data[0]["lat"]),
        float(data[0]["lon"])
    )


def search_businesses(city, category):

    location = find_city(city)

    if not location:
        return []

    lat, lon = location

    category_filter = CATEGORIES[category]

    if category_filter:
        condition = category_filter + '["name"]'
    else:
        condition = '["name"]'

    query = f"""
    [out:json][timeout:90];
    (
      nwr{condition}(around:15000,{lat},{lon});
    );
    out center tags;
    """

    response = requests.post(
        OVERPASS,
        data={"data": query},
        headers=HEADERS,
        timeout=120
    )

    response.raise_for_status()

    return response.json().get("elements", [])


def prepare_leads(elements):

    leads = []
    seen = set()

    for item in elements:

        tags = item.get("tags", {})

        name = tags.get("name", "").strip()

        if not name:
            continue

        address = ", ".join(filter(None, [
            tags.get("addr:housenumber", ""),
            tags.get("addr:street", ""),
            tags.get("addr:suburb", ""),
            tags.get("addr:city", ""),
            tags.get("addr:state", "")
        ]))

        website = (
            tags.get("website", "")
            or tags.get("contact:website", "")
        )

        osm_phone = (
            tags.get("phone", "")
            or tags.get("contact:phone", "")
        )

        mobile = get_mobile(osm_phone)

        office = ""

        if osm_phone and not mobile:
            office = osm_phone

        owner = ""

        if website:

            details = website_details(website)

            if not mobile:
                mobile = details["mobile"]

            if not office:
                office = details["office"]

            owner = details["owner"]

        key = (name.lower(), address.lower())

        if key in seen:
            continue

        seen.add(key)

        business_type = (
            tags.get("shop")
            or tags.get("industrial")
            or tags.get("office")
            or tags.get("amenity")
            or tags.get("tourism")
            or "Other"
        )

        sources = []

        if osm_phone:
            sources.append("OpenStreetMap")

        if website:
            sources.append("Official website checked")

        if not sources:
            sources.append("No public number found")

        leads.append({

            "Business Name": name,

            "Owner / Contact Person Name":
                owner or "Not publicly listed",

            "Direct Business Mobile Number":
                mobile or "Not publicly listed",

            "Office Contact Number":
                office or "Not publicly listed",

            "Business Address":
                address or "Not available",

            "Website":
                website or "Not available",

            "Number Source":
                ", ".join(sources),

            "Verification Status":
                "Not independently verified",

            "Annual Turnover":
                "Not publicly available",

            "Business Type":
                business_type,

            "Registration Type":
                "Not confirmed"

        })

        time.sleep(0.2)

    return leads


st.sidebar.header("Search Business Leads")

city = st.sidebar.text_input(
    "City / District",
    placeholder="Example: Vijayawada"
)

category = st.sidebar.selectbox(
    "Business Category",
    list(CATEGORIES.keys())
)

st.sidebar.info(
    "Search includes registered and unregistered businesses. "
    "Registration status requires separate verification."
)

if st.sidebar.button("🔍 Search Leads"):

    if not city.strip():

        st.warning("Please enter a city.")

    else:

        try:

            with st.spinner("Collecting business information..."):

                elements = search_businesses(
                    city,
                    category
                )

                leads = prepare_leads(elements)

                st.session_state["leads"] = leads

            st.success(
                f"{len(leads)} business leads collected."
            )

        except Exception as error:

            st.error("Unable to complete search.")
            st.caption(str(error))


if "leads" in st.session_state:

    df = pd.DataFrame(
        st.session_state["leads"]
    )

    st.subheader("Business Lead Database")

    st.metric(
        "Total Business Leads",
        len(df)
    )

    st.dataframe(
        df,
        use_container_width=True,
        hide_index=True
    )

    output = io.BytesIO()

    with pd.ExcelWriter(
        output,
        engine="openpyxl"
    ) as writer:

        df.to_excel(
            writer,
            index=False,
            sheet_name="Business Leads"
        )

    st.download_button(
        "📥 Download Excel File",
        data=output.getvalue(),
        file_name="Business_Loan_Leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )
