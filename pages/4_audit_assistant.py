import streamlit as st
import pandas as pd
import sqlite3
from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key
from datetime import datetime
import logging
logging.basicConfig(filename='audit.log', level=logging.INFO, format='%(asctime)s - %(message)s')

def get_conn():
    conn = sqlite.connect("secure_auditor.db")
    key = get_encryption_key()
    conn.execute(f"PRAGMA key='x\"{key}\"';")
    logging.info(f"Database accessed at {datetime.now()}")
    return conn

def load_audit_checklist():
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM audit_checklist", conn)
    conn.close()
    return df

st.set_page_config(page_title="Jessy Manager - Audit Assistant", layout="wide")
st.title("✅ Jessy Manager - The Audit Assistant")
st.markdown("Review audit checklists and record compliance observations.")

# Load audit checklist
df = load_audit_checklist()

# Filters
st.sidebar.header("🔍 Filter")
areas = st.sidebar.multiselect("Audit Area", options=df["Audit Area"].unique(), default=list(df["Audit Area"].unique()))
df_filtered = df[df["Audit Area"].isin(areas)]

# Display filtered audit entries
st.subheader("📝 Audit Checklist")

for idx, row in df_filtered.iterrows():
    with st.expander(f"{row['Audit Area']} - {row['Question']}"):
        col1, col2 = st.columns(2)
        col1.markdown(f"**Compliant:** `{row['Compliant (Yes/No)']}`")
        col2.markdown(f"**Remarks:** `{row['Remarks']}`")

        new_compliant = st.radio("Update Compliance", ["Yes", "No"], index=0 if row["Compliant (Yes/No)"] == "Yes" else 1, key=f"comp_{idx}")
        new_remarks = st.text_area("Update Remarks", row["Remarks"], key=f"remarks_{idx}")

        if st.button("💾 Save Updates", key=f"save_{idx}"):
            conn = get_conn()
            cursor = conn.cursor()
            cursor.execute(f"""
                UPDATE audit_checklist 
                SET "Compliant (Yes/No)"=?, "Remarks"=? 
                WHERE rowid=? 
            """, (new_compliant, new_remarks, idx+1))
            conn.commit()
            conn.close()
            st.success("✅ Updated successfully!")

st.subheader("➕ Add New Audit Entry")      
with st.form("new_audit_form"):
    area = st.text_input("Audit Area")
    question = st.text_area("Question")
    compliant = st.radio("Compliant", ["Yes", "No"])
    remarks = st.text_area("Remarks")
    submit = st.form_submit_button("➕ Add Entry")

if submit:
    conn = get_conn()
    cursor = conn.cursor()
    cursor.execute("""
        INSERT INTO audit_checklist("Audit Area", "Question", "Compliant (Yes/No)", "Remarks")
        VALUES (?, ?, ?, ?)
    """, (area, question, compliant, remarks))
    conn.commit()
    conn.close()
    st.success("✅ New audit entry added!")

# Bulk export
with st.expander("📦 Export Entire Filtered Checklist"):
    csv = df_filtered.to_csv(index=False).encode('utf-8')
    st.download_button("Download CSV", data=csv, file_name="filtered_audit_checklist.csv", mime="text/csv")