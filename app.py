import streamlit as st
import requests
import pandas as pd
from io import BytesIO

st.set_page_config(page_title="Business Loan Lead Generator", page_icon="📊", layout="wide")
st.title("📊 Business Loan Lead Generator")
st.caption("Personal trial using public OpenStreetMap listings — no Google API key or payment card")

st.info("This version uses public map data. It does not require a Google API key or payment card.")
st.warning("Turnover is not available or verified in public map listings. The turnover selection is only a target preference.")

location = st.text_input("Location", placeholder="e.g. Vijayawada, Andhra Pradesh")
category = st.selectbox("Business category", ["All businesses", "Manufacturing", "Wholesale and trading", "Retail shops", "Transport and logistics", "Hotels and restaurants", "Construction", "Automobile businesses"])
turnover = st.selectbox("Target annual turnover (preference only)", ["Any / not specified", "₹10 lakh – ₹50 lakh", "₹50 lakh – ₹5 crore", "₹5 crore – ₹25 crore", "Above ₹25 crore"])
limit = st.slider("Maximum results", 5, 50, 25)

def geocode(place):
    r = requests.get("https://nominatim.openstreetmap.org/search",
        params={"q": place, "format": "jsonv2", "limit": 1},
        headers={"User-Agent": "PersonalBusinessLeadResearch/1.0"}, timeout=25)
    r.raise_for_status()
    data = r.json()
    return (float(data[0]["lat"]), float(data[0]["lon"]), data[0].get("display_name", place)) if data else None

def search_places(lat, lon):
    query = f"""[out:json][timeout:25];(
      nwr(around:10000,{lat},{lon})["name"]["shop"];
      nwr(around:10000,{lat},{lon})["name"]["office"];
      nwr(around:10000,{lat},{lon})["name"]["industrial"];
      nwr(around:10000,{lat},{lon})["name"]["craft"];
      nwr(around:10000,{lat},{lon})["name"]["tourism"];
      nwr(around:10000,{lat},{lon})["name"]["amenity"~"restaurant|cafe|hotel|fuel|car_repair"];
    );out center tags;"""
    r = requests.post("https://overpass-api.de/api/interpreter", data={"data": query},
        headers={"User-Agent": "PersonalBusinessLeadResearch/1.0"}, timeout=60)
    r.raise_for_status()
    return r.json().get("elements", [])

def build_rows(elements):
    rows, seen = [], set()
    category_keys = {
        "Manufacturing": ["industrial", "manufact"],
        "Wholesale and trading": ["wholesale", "trade"],
        "Retail shops": ["shop", "retail"],
        "Transport and logistics": ["transport", "logistics"],
        "Hotels and restaurants": ["hotel", "restaurant", "cafe"],
        "Construction": ["construction", "builder"],
        "Automobile businesses": ["car", "motor", "vehicle"]
    }
    terms = category_keys.get(category, [])
    for e in elements:
        t = e.get("tags", {})
        name = t.get("name", "").strip()
        if not name:
            continue
        searchable = " ".join([name] + list(t.values())).lower()
        if terms and not any(x in searchable for x in terms):
            continue
        phone = t.get("phone") or t.get("contact:phone") or "Not publicly listed"
        key = (name.lower(), phone)
        if key in seen:
            continue
        seen.add(key)
        address = ", ".join(x for x in [t.get("addr:housenumber"), t.get("addr:street"), t.get("addr:suburb"), t.get("addr:city"), t.get("addr:state"), t.get("addr:postcode")] if x) or "Address not listed"
        rows.append({
            "Business name": name,
            "Phone number": phone,
            "Address": address,
            "Category": t.get("shop") or t.get("office") or t.get("industrial") or t.get("amenity") or t.get("craft") or t.get("tourism") or "Not specified",
            "Website": t.get("website") or t.get("contact:website") or "",
            "Annual turnover": "Not publicly verified",
            "Turnover target preference": turnover,
            "Source": "OpenStreetMap"
        })
    return rows

if st.button("Generate business leads", type="primary", use_container_width=True):
    if not location.strip():
        st.error("Enter a location first.")
    else:
        try:
            with st.spinner("Searching public business listings..."):
                place = geocode(location.strip())
                if not place:
                    st.error("Location not found. Try a nearby city or district.")
                else:
                    elements = search_places(place[0], place[1])
                    st.session_state["leads"] = build_rows(elements)[:limit]
                    st.session_state["matched"] = place[2]
        except Exception as ex:
            st.error(f"Search unavailable: {ex}")
            st.info("Free public map services can have temporary limits. Please try again later.")

if "leads" in st.session_state:
    df = pd.DataFrame(st.session_state["leads"])
    st.caption("Matched location: " + st.session_state.get("matched", ""))
    if df.empty:
        st.info("No matching listings found. Try another location or category.")
    else:
        st.dataframe(df, use_container_width=True, hide_index=True)
        out = BytesIO()
        with pd.ExcelWriter(out, engine="openpyxl") as writer:
            df.to_excel(writer, index=False, sheet_name="Business Leads")
        st.download_button("Download Excel", out.getvalue(), "business_loan_leads.xlsx",
            "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet", use_container_width=True)
        st.caption("Verify details before contacting. Phone numbers are only present when publicly mapped.")

st.divider()
st.caption("Data © OpenStreetMap contributors. Coverage varies. This is not a verified company or turnover database. Respect applicable privacy and telemarketing rules.")
