import streamlit as st
import pandas as pd
import sqlite3
from io import BytesIO
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet
from reportlab.lib.pagesizes import A4
from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key

def get_conn():
    conn = sqlite.connect("secure_auditor.db")
    key = get_encryption_key()
    conn.execute(f"PRAGMA key='x\"{key}\"';")
    return conn

def load_regulations():
    conn = get_conn()
    df = pd.read_sql("SELECT * FROM regulations", conn)
    conn.close()
    return df

df = load_regulations()
st.set_page_config(page_title="Jessy Manager - Auditor & Normative Librarian", layout="wide")
st.title("📚 Jessy Manager - The Auditor & Normative Librarian")

st.markdown("Search and export regulatory clauses and standards.")

# Filters
category = st.sidebar.multiselect("Category", df["Category"].unique(), default=list(df["Category"].unique()))
search_term = st.sidebar.text_input("Search Regulation Title / Description")

filtered_df = df[df["Category"].isin(category)]
if search_term:
    filtered_df = filtered_df[
        filtered_df["Title"].str.contains(search_term, case=False, na=False) |
        filtered_df["Description"].str.contains(search_term, case=False, na=False)
    ]

# Function to generate PDF
def generate_pdf(row):
    buffer = BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=A4)
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph(f"<b>Section:</b> {row['Section']}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Clause:</b> {row['Clause']}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Title:</b> {row['Title']}", styles["Heading2"]))
    elements.append(Paragraph(f"<b>Description:</b> {row['Description']}", styles["BodyText"]))
    elements.append(Paragraph(f"<b>Category:</b> {row['Category']}", styles["Normal"]))
    elements.append(Paragraph(f"<b>Reference Link:</b> {row['Reference Link']}", styles["Normal"]))
    elements.append(Spacer(1, 12))

    doc.build(elements)
    pdf_bytes = buffer.getvalue()
    buffer.close()
    return pdf_bytes

# Display results
st.subheader("📋 Filtered Regulations")

if not filtered_df.empty:
    for _, row in filtered_df.iterrows():
        with st.expander(f"📄 {row['Clause']} - {row['Title']}"):
            st.markdown(f"**Section:** {row['Section']}")
            st.markdown(f"**Clause:** {row['Clause']}")
            st.markdown(f"**Title:** {row['Title']}")
            st.markdown(f"**Description:** {row['Description']}")
            st.markdown(f"**Category:** {row['Category']}")
            st.markdown(f"[Reference Link]({row['Reference Link']})")

            pdf_bytes = generate_pdf(row)
            st.download_button(
                label="📥 Download PDF",
                data=pdf_bytes,
                file_name=f"{row['Clause'].replace(' ', '_')}_regulation.pdf",
                mime="application/pdf"
            )
else:
    st.warning("No regulations match your filters.")