import streamlit as st
import requests
import pandas as pd
import re
import time
from io import BytesIO
from bs4 import BeautifulSoup
from urllib.parse import urljoin, urlparse

st.set_page_config(page_title="Business Loan Lead Generator", layout="wide")

st.title("Business Loan Lead Generator")
st.caption("Find businesses and their publicly listed contact details.")

HEADERS = {
    "User-Agent": "BusinessLeadResearch/1.0 (contact: user)"
}

def find_phones(text):
    found = set()
    pattern = r'(?:\+91[\s.-]*|0)?([6-9]\d{9})'

    for match in re.findall(pattern, text):
        found.add(match)

    return sorted(found)


def check_website(website):
    if not website or website == "Not Available":
        return []

    if not website.startswith(("http://", "https://")):
        website = "https://" + website

    try:
        parsed = urlparse(website)
        if not parsed.hostname:
            return []

        pages = [website]
        phones = set()

        response = requests.get(
            website, headers=HEADERS, timeout=10
        )
        response.raise_for_status()

        soup = BeautifulSoup(response.text, "html.parser")
        phones.update(find_phones(soup.get_text(" ", strip=True)))

        for link in soup.find_all("a", href=True):
            href = link["href"]
            label = (link.get_text(" ", strip=True) + " " + href).lower()

            if any(word in label for word in ["contact", "about"]):
                next_url = urljoin(website, href)
                if urlparse(next_url).hostname == parsed.hostname:
                    if next_url not in pages:
                        pages.append(next_url)

        for page in pages[1:3]:
            try:
                page_response = requests.get(
                    page, headers=HEADERS, timeout=8
                )
                page_response.raise_for_status()
                page_soup = BeautifulSoup(
                    page_response.text, "html.parser"
                )
                phones.update(
                    find_phones(
                        page_soup.get_text(" ", strip=True)
                    )
                )
                time.sleep(0.5)
            except requests.RequestException:
                continue

        return sorted(phones)

    except requests.RequestException:
        return []


def get_address(tags):
    fields = [
        "addr:housenumber",
        "addr:street",
        "addr:suburb",
        "addr:city",
        "addr:district",
        "addr:state"
    ]
    return ", ".join(
        tags[key] for key in fields if tags.get(key)
    )


def get_category(tags):
    for key in [
        "shop", "craft", "office", "industrial",
        "amenity", "tourism", "landuse"
    ]:
        if tags.get(key):
            return tags[key]
    return "Business"


if "leads" not in st.session_state:
    st.session_state.leads = []

city = st.text_input(
    "City / District",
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
        "Industrial"
    ]
)

radius = st.slider("Search Radius (KM)", 5, 200, 25)

category_filters = {
    "Manufacturing": ['["craft"]', '["industrial"]'],
    "Wholesale": ['["shop"="wholesale"]'],
    "Retail": ['["shop"]'],
    "Hotels": ['["tourism"="hotel"]'],
    "Restaurants": ['["amenity"="restaurant"]'],
    "Offices": ['["office"]'],
    "Industrial": ['["landuse"="industrial"]']
}

if st.button("Search Business Leads", type="primary"):

    if not city.strip():
        st.error("Please enter a city.")
    else:
        try:
            with st.spinner("Finding business listings..."):

                geo = requests.get(
                    "https://nominatim.openstreetmap.org/search",
                    params={
                        "q": city + ", India",
                        "format": "json",
                        "limit": 1
                    },
                    headers=HEADERS,
                    timeout=20
                )
                geo.raise_for_status()
                locations = geo.json()

                if not locations:
                    st.error("City not found. Try another name.")
                else:
                    lat = float(locations[0]["lat"])
                    lon = float(locations[0]["lon"])
                    distance = radius * 1000

                    filters = category_filters.get(
                        category, ['["name"]']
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

                    result = requests.post(
                        "https://overpass-api.de/api/interpreter",
                        data={"data": query},
                        headers=HEADERS,
                        timeout=150
                    )
                    result.raise_for_status()

                    elements = result.json().get("elements", [])

                    leads = []
                    seen = set()

                    for item in elements:
                        tags = item.get("tags", {})
                        name = tags.get("name", "").strip()

                        if not name:
                            continue

                        address = get_address(tags) or city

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

                        numbers = set(find_phones(phone))

                        leads.append({
                            "Business Name": name,
                            "Phone Number": ", ".join(sorted(numbers)),
                            "Address": address,
                            "Website": website,
                            "Category": get_category(tags),
                            "Data Source": "OpenStreetMap"
                        })

                    st.info(
                        f"Found {len(leads)} business listings."
                    )

                    website_count = 0

                    progress = st.progress(0)

                    for index, lead in enumerate(leads):
                        if lead["Website"] and website_count < 50:
                            website_numbers = check_website(
                                lead["Website"]
                            )

                            existing_numbers = set(
                                lead["Phone Number"].split(", ")
                            ) if lead["Phone Number"] else set()

                            combined = existing_numbers.union(
                                website_numbers
                            )

                            lead["Phone Number"] = ", ".join(
                                sorted(combined)
                            )

                            if website_numbers:
                                lead["Data Source"] += (
                                    " + Official Website"
                                )

                            website_count += 1

                        progress.progress(
                            (index + 1) / max(len(leads), 1)
                        )

                    existing = {
                        (
                            row["Business Name"].lower(),
                            row["Address"].lower()
                        )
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
                            existing.add(key)
                            added += 1

                    st.success(
                        f"Added {added} new businesses. "
                        "Duplicate businesses were excluded."
                    )

        except Exception as error:
            st.error(f"Search error: {error}")
            st.info(
                "Public map services have usage limits. "
                "Please try again later."
            )

if st.session_state.leads:

    df = pd.DataFrame(st.session_state.leads)

    st.subheader("Collected Business Leads")

    st.metric("Total Businesses", len(df))

    with_numbers = df[
        df["Phone Number"].fillna("") != ""
    ]

    st.metric("Businesses with Phone Numbers", len(with_numbers))

    st.dataframe(df, use_container_width=True)

    output = BytesIO()

    with pd.ExcelWriter(output, engine="openpyxl") as writer:
        df.to_excel(
            writer,
            index=False,
            sheet_name="Business Leads"
        )

    st.download_button(
        "Download Excel File",
        data=output.getvalue(),
        file_name="Business_Leads.xlsx",
        mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet"
    )

    if st.button("Clear All Leads"):
        st.session_state.leads = []
        st.rerun()

st.caption(
    "Phone numbers are collected only when publicly listed. "
    "Missing numbers are not invented. Website checks are limited "
    "to the business's own website."
)
