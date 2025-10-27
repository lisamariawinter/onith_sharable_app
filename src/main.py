import streamlit as st
import json
import os
from pathlib import Path
import io

st.set_page_config(layout="wide")

# UI Styling
st.markdown("""
    <style>
    html, body, [class*="css"]  {
        font-size: 0.85em !important;
    }
    </style>
""", unsafe_allow_html=True)

# Caching
#@st.cache_data
def load_findings(path):
    with open(path, "r") as f:
        return json.load(f)

# Load data depending on sharable mode
findings_data = []
term_info = {}
synonym_to_main = {}

default_filename = "progress_manual_mapping.json"
desktop_path = Path.home() / "Desktop"
save_dir = desktop_path / default_filename

# Sidebar switch to include term info
include_term_info = st.sidebar.toggle("Include Term Info", value=True)

# File uploaders
uploaded_findings = st.file_uploader("📄 Upload your 'terms_for_manualmapping' JSON file", type="json", key="findings")
uploaded_hpath = None
if include_term_info:
    uploaded_hpath = st.file_uploader("📘 Upload your 'hpath_term_info' JSON file", type="json", key="hpath")

# Load data
if uploaded_findings and (uploaded_hpath or not include_term_info):
    findings_data = json.load(uploaded_findings)
    if include_term_info and uploaded_hpath:
        hpath_data = json.load(uploaded_hpath)
        term_info = hpath_data["term_info"]
        synonym_to_main = hpath_data["synonym_to_main"]
else:
    st.warning("Please upload the required JSON files.")
    st.stop()

# Prepare findings
findings = []
for item in findings_data:
    entry = {"Finding": item.get("Original Term", "N/A")}
    if "Organ" in item:
        entry["Details"] = f"Organ: {item['Organ']}"
    findings.append(entry)

row_term_orders = [item["Row Term Order"] for item in findings_data]

if "selections" not in st.session_state:
    st.session_state.selections = [None] * len(findings)

# Sidebar: Download current progress
if any(selection is not None for selection in st.session_state.selections):
    data = {"selections": st.session_state.selections}
    json_str = json.dumps(data, indent=2)
    buffer = io.BytesIO(json_str.encode("utf-8"))

    st.sidebar.download_button(
        label="💾 Save Progress",
        data=buffer,
        file_name="progress_manual_mapping.json",
        mime="application/json"
    )
else:
    st.sidebar.info("Make some selections to enable download.")



# Sidebar uploader for loading saved progress
uploaded_progress = st.sidebar.file_uploader("Load Progress", type="json", key="progress")

if uploaded_progress:
    try:
        data = json.load(uploaded_progress)
        st.session_state.selections = data.get("selections", [None] * len(findings))
        st.toast("Progress loaded successfully!", icon="✅")
    except Exception as e:
        st.toast(f"Failed to load progress: {e}", icon="❌")



# Sidebar
st.sidebar.markdown("---")
st.sidebar.markdown("""
### ℹ️ Instructions
- Use the dropdowns to manually map each of your original terms to a standardized ontology term.
- The dropdown menu suggests the most similar terms first, but you can search interactively.
- If the exact term is not available, map it to the next available parent term.
- Leave the dropdown empty to exclude a term from the lesion dictionary (i.e. this term is actually synonym to "no alteration observed" or "normal"; the finding will not be removed from the dataset, but will be mapped to "NORMAL" instead)
- Click **Save Progress** regularly to avoid losing your work.
""")

# Main UI
st.subheader("Manual Term Mapping")

# Dynamically determine column names
example_entry = findings[0]
column_keys = [key for key in example_entry.keys() if key not in ["Row Term Order"]]

header_cols = st.columns([3, 4, 9])
for i, key in enumerate(column_keys[:2]):
    with header_cols[i]:
        st.markdown(f"**{key}**")
with header_cols[2]:
    st.markdown("**Mapped Term or Synonym**")

for idx, term in enumerate(findings):
    has_details = "Details" in term
    cols = st.columns([3, 4, 9]) if has_details else st.columns([3, 9])

    with cols[0]:
        st.markdown(term["Finding"])

    if has_details:
        with cols[1]:
            st.markdown(term["Details"])

    with cols[-1]:  # Always the last column
        c1, c2 = st.columns([10, 1])
        selection = st.session_state.selections[idx]
        with c1:
            selected = st.selectbox(
                "Select term",
                options=[""] + row_term_orders[idx],
                key=f"select_{idx}",
                index=0 if not selection or selection not in row_term_orders[idx] else row_term_orders[idx].index(selection) + 1,
                label_visibility="collapsed"
            )
        st.session_state.selections[idx] = selected if selected else None

        with c2:
            if include_term_info and selected:
                with st.popover("ℹ️"):
                    main_term = synonym_to_main.get(selected, selected)
                    info = term_info.get(main_term)
                    if info:
                        st.markdown(f"""
                        assigned hpath main term:<br>
                        <strong>{info['main_term']}</strong><br>
                        <b>Parent:</b> {info['parent_term']}<br>
                        <b>Definition:</b> {info['definition']}<br>
                        """, unsafe_allow_html=True)
            elif include_term_info:
                st.button("ℹ️", key=f"info_disabled_{idx}", disabled=True)
