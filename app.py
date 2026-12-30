"""Streamlit dashboard for the lost-and-found desk.

Run: streamlit run app.py
"""
from __future__ import annotations

import sys
from datetime import date
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent / "src"))

import streamlit as st

from lostfound import analytics, messages
from lostfound.claims import ClaimSession, make_claim_code, set_secret
from lostfound.matcher import find_matches
from lostfound.models import CATEGORIES, LOCATION_ZONE, Report
from lostfound.sample import sample_reports
from lostfound.store import ReportStore

st.set_page_config(page_title="Lost and Found Matcher", layout="wide")
st.title("Lost and Found Matcher")
st.caption(
    "Universities, bus terminals aur offices ke liye gumshuda cheezon ko "
    "mili hui cheezon se match karein — text, category, rang, brand, "
    "jagah aur tareekh ki bunyaad par."
)

if "store" not in st.session_state:
    st.session_state.store = ReportStore(sample_reports())
    st.session_state.claims = {}
store: ReportStore = st.session_state.store

tab_match, tab_add, tab_claim, tab_analytics = st.tabs(
    ["Matches", "Add report", "Claim verification", "Analytics"]
)

with tab_match:
    lost_reports = store.list(kind="lost", status="open")
    if not lost_reports:
        st.info("No open lost reports.")
    else:
        labels = {f"{r.id} — {r.title}": r for r in lost_reports}
        choice = st.selectbox("Lost report", list(labels))
        lost = labels[choice]
        min_score = st.slider("Minimum score", 0.0, 1.0, 0.25, 0.05)
        results = find_matches(lost, store.list(kind="found"), min_score=min_score)
        if not results:
            st.warning("Is report ka koi match nahi mila.")
        for result in results:
            found = store.get(result.found_id)
            st.subheader(f"{found.title} — {result.band} ({result.score:.0%})")
            st.write("Reasons:", ", ".join(result.reasons) or "—")
            st.json(result.to_dict())
            st.text_area(
                "Roman Urdu notification",
                messages.match_notification(lost, found, result),
                key=f"msg-{lost.id}-{found.id}",
            )

with tab_add:
    with st.form("add-report"):
        kind = st.selectbox("Kind", ["lost", "found"])
        title = st.text_input("Title")
        description = st.text_area("Description (English / Roman Urdu)")
        category = st.selectbox("Category", list(CATEGORIES))
        colour = st.text_input("Colour (e.g. black / kala)")
        brand = st.text_input("Brand")
        location = st.selectbox("Location", [""] + sorted(LOCATION_ZONE))
        contact_name = st.text_input("Contact name")
        contact_phone = st.text_input("Contact phone")
        secret_question = st.text_input("Secret question (found items only)")
        secret_answer = st.text_input("Secret answer", type="password")
        submitted = st.form_submit_button("Add report")
    if submitted and title.strip():
        report = Report(
            kind=kind, title=title, description=description, category=category,
            colour=colour, brand=brand, location=location,
            reported_on=date.today(), contact_name=contact_name,
            contact_phone=contact_phone,
        )
        if secret_question and secret_answer:
            set_secret(report, secret_question, secret_answer)
        store.add(report)
        st.success(f"Report {report.id} add ho gayi.")

with tab_claim:
    found_reports = [r for r in store.list(kind="found") if r.secret_question]
    if not found_reports:
        st.info("Kisi found item par secret question set nahi hai.")
    else:
        labels = {f"{r.id} — {r.title}": r for r in found_reports}
        found = labels[st.selectbox("Found item", list(labels))]
        st.write("Verification question:", found.secret_question)
        answer = st.text_input("Claimant ka jawab")
        if st.button("Verify claim"):
            session = st.session_state.claims.setdefault(
                found.id, ClaimSession(report_id=found.id)
            )
            result = session.try_answer(found, answer)
            if result["verified"]:
                code = make_claim_code()
                store.update_status(found.id, "claimed")
                st.success(messages.claim_confirmation(found, code))
            else:
                st.error(f"{result['message']} (attempts left: {result['attempts_left']})")

with tab_analytics:
    summary = analytics.summarise(store.list())
    col1, col2, col3, col4 = st.columns(4)
    col1.metric("Total reports", summary["total_reports"])
    col2.metric("Lost", summary["lost"])
    col3.metric("Found", summary["found"])
    col4.metric("Match rate", f"{summary['match_rate']:.0%}")
    st.json(summary)
    st.dataframe([r.public_dict() for r in store.list()])
