"""Optional Streamlit client for the local FastAPI service."""

import os

import requests
import streamlit as st

st.set_page_config(page_title="TraceNote", page_icon="📚", layout="centered")
base = os.environ.get("TRACENOTE_API", "http://127.0.0.1:8000").rstrip("/")
st.title("TraceNote")
st.caption("Research with local Qwen and trace each citation to its passage.")
src = st.radio("Sources", ["Sample notes", "Web", "Public URL"], horizontal=True)
url = st.text_input("Public page URL") if src == "Public URL" else None
query = st.text_area("Research question", placeholder="How does RAG use citations?")
mode = st.selectbox("Answer mode", ["qwen", "extractive"])
if st.button("Research", type="primary", disabled=len(query.strip()) < 3):
    with st.spinner("Finding passages and preparing your answer…"):
        try:
            r = requests.post(
                base + "/research",
                json=dict(
                    query=query,
                    mode=mode,
                    url=url,
                    source={
                        "Sample notes": "sample",
                        "Web": "web",
                        "Public URL": "url",
                    }[src],
                ),
                timeout=1200,
            )
            if r.ok:
                st.session_state["report"] = r.json()
            else:
                st.error(str(r.json().get("detail")))
        except requests.RequestException:
            st.error("Could not reach the local server. Start the API and retry.")
if st.sidebar.button("Load history"):
    try:
        r = requests.get(base + "/sessions", timeout=10)
        r.raise_for_status()
        st.session_state["history"] = r.json()
    except requests.RequestException:
        st.sidebar.error("History unavailable.")
for record in st.session_state.get("history", []):
    if st.sidebar.button(record["query"], key=str(record["id"])):
        try:
            r = requests.get(f"{base}/sessions/{record['id']}", timeout=15)
            r.raise_for_status()
            st.session_state["report"] = r.json()
        except requests.RequestException:
            st.sidebar.error("Cannot open this report.")
if "report" in st.session_state:
    data = st.session_state["report"]
    st.divider()
    st.subheader(data["query"])
    st.caption(f"{data['source']} · {data['mode']} · {len(data['sources'])} sources")
    if data.get("warning"):
        st.warning(data["warning"])
    st.text(data["answer"])
    for item in data["sources"]:
        with st.expander(f"[{item['id']}] {item['title']} · {item['kind']}"):
            st.text(item["excerpt"])
            if item["url"].startswith(("https://", "http://")):
                st.link_button("Read reference", item["url"])
