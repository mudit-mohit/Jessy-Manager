# === TOP MODULES ===
import streamlit as st
import pandas as pd
import plotly.express as px
from datetime import datetime
from io import BytesIO
from fpdf import FPDF
from PIL import Image
import plotly.io as pio
import csv
import xlsxwriter
import os 
import zipfile
from streamlit.components.v1 import html
import base64
import smtplib
from email.mime.text import MIMEText
from email.mime.multipart import MIMEMultipart
from email.mime.application import MIMEApplication
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import getSampleStyleSheet
import tempfile
from email.message import EmailMessage
from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key
import logging
logging.basicConfig(filename='audit.log', level=logging.INFO, format='%(asctime)s - %(message)s')

def get_conn():
    conn = sqlite.connect("secure_auditor.db")
    key = get_encryption_key()
    conn.execute(f"PRAGMA key='x\"{key}\"';")
    return conn 

conn = get_conn()
df = pd.read_sql("SELECT * FROM training_sessions", conn, parse_dates=["date"])
conn.close()
# === PAGE CONFIG ===
st.set_page_config(page_title="Jessy Manager - Training Coordinator", layout="wide")
st.title("📚 Jessy Manager - Training & Emergency Coordinator")

# === LOAD & FIX CSV ===
csv_path = "data/mock_training_drills.csv"
df = pd.read_csv(csv_path, parse_dates=["Date"], quoting=csv.QUOTE_ALL)

if "Email" not in df.columns:
    instructor_emails = {
        name: f"{name.lower().replace(' ', '_')}@example.com"
        for name in df["Instructor"].unique()
    }
    df["Email"] = df["Instructor"].map(instructor_emails)
    df.to_csv(csv_path, index=False, quoting=csv.QUOTE_ALL)

# === SIDEBAR FILTERS ===
st.sidebar.header("🔍 Filter Sessions")
start_date = st.sidebar.date_input("Start Date", df["Date"].min(), key="start")
end_date = st.sidebar.date_input("End Date", df["Date"].max(), key="end")
statuses = st.sidebar.multiselect("Status", df["Status"].unique(), default=list(df["Status"].unique()), key="status")
instructors = st.sidebar.multiselect("Instructor", df["Instructor"].unique(), default=list(df["Instructor"].unique()), key="instructor")

filtered = df[
    (df["Date"] >= pd.to_datetime(start_date)) &
    (df["Date"] <= pd.to_datetime(end_date)) &
    (df["Status"].isin(statuses)) &
    (df["Instructor"].isin(instructors))
]

# === KPIs ===
col1, col2, _ = st.columns(3)
col1.metric("Total Sessions", len(filtered))
col2.metric("Unique Instructors", filtered["Instructor"].nunique())

# === CHARTS ===
st.subheader("📊 Training Trends Dashboard")

fig_pie = px.pie(filtered, names="Status", title="Training Status Breakdown")
st.plotly_chart(fig_pie, use_container_width=True)
st.download_button("📤 Export Pie (PNG)", pio.to_image(fig_pie, format="png"), file_name="status_pie.png")
st.download_button("📄 Export Pie (PDF)", pio.to_image(fig_pie, format="pdf"), file_name="status_pie.pdf")

instructor_df = filtered["Instructor"].value_counts().reset_index()
instructor_df.columns = ["Instructor", "Sessions"]
fig_bar = px.bar(instructor_df, x="Instructor", y="Sessions", title="Sessions per Instructor")
st.plotly_chart(fig_bar, use_container_width=True)

st.download_button("📤 Export Bar (PNG)", pio.to_image(fig_bar, format="png"), file_name="instructor_bar.png")
st.download_button("📄 Export Bar (PDF)", pio.to_image(fig_bar, format="pdf"), file_name="instructor_bar.pdf")

filtered["Month"] = filtered["Date"].dt.to_period("M").astype(str)
month_df = filtered["Month"].value_counts().sort_index().reset_index()
month_df.columns = ["Month", "Sessions"]
fig_line = px.line(month_df, x="Month", y="Sessions", markers=True, title="Monthly Training Trends")
st.plotly_chart(fig_line, use_container_width=True)
st.download_button("📤 Export Line (PNG)", pio.to_image(fig_line, format="png"), file_name="trend_line.png")
st.download_button("📄 Export Line (PDF)", pio.to_image(fig_line, format="pdf"), file_name="trend_line.pdf")

filtered = filtered.copy()
filtered["End Date"] = filtered["Date"] + pd.Timedelta(days=1)

st.subheader("📅 Training Calendar Timeline")
timeline_fig = px.timeline(filtered.sort_values("Date"), x_start="Date", x_end="End Date", y="Instructor", color="Status", title="Training Timeline")
timeline_fig.update_yaxes(autorange="reversed")
st.plotly_chart(timeline_fig, use_container_width=True)

# === EXPORT SECTION ===
with st.expander("📥 Export Filtered Sessions", expanded=True):
    st.markdown("Download the filtered sessions data in your preferred format:")
    csv_data = filtered.to_csv(index=False).encode('utf-8')
    st.download_button("⬇️ Download CSV", data=csv_data, file_name="filtered_sessions.csv", mime="text/csv")

    excel_buf = BytesIO()
    with pd.ExcelWriter(excel_buf, engine='xlsxwriter') as writer:
        filtered.to_excel(writer, index=False, sheet_name="Sessions")
    excel_buf.seek(0)
    st.download_button("⬇️ Download Excel", data=excel_buf.getvalue(), file_name="filtered_sessions.xlsx", mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")

# === SUMMARY REPORT PDF ===
st.subheader("🧾 Export Summary Report")
if st.button("📄 Download Full Summary PDF"):
    pdf = FPDF()
    pdf.add_page()
    pdf.set_font("Arial", "B", 12)
    pdf.cell(0, 10, "Filtered Training Sessions", ln=True)
    pdf.ln(10)

    pdf.set_font("Arial", "", 10)
    pdf.cell(0, 10, f"Total Sessions: {len(filtered)}", ln=True)
    pdf.cell(0, 10, f"Unique Instructors: {filtered['Instructor'].nunique()}", ln=True)
    pdf.ln(10)

    pdf.set_font("Arial", "B", 10)
    for _, row in filtered.iterrows():
        row_data = f"{row['Date'].strftime('%Y-%m-%d')} - {row['Title']} ({row['Status']})"
        pdf.cell(0, 8, row_data, ln=True)

    pdf_output = pdf.output(dest='S')
    pdf_buffer = BytesIO(pdf_output)
    st.download_button("⬇️ Download Summary PDF", data=pdf_buffer, file_name="session.pdf", mime="application/pdf")

# === CERTIFICATE GENERATION ===
def generate_certificate_pdf(session_title, date, instructor, participant_name="[Employee Name]"):
    pdf = FPDF(orientation='L', unit='mm', format='A4')
    pdf.add_page()
    pdf.set_font("Helvetica", 'B', 26)
    pdf.set_text_color(0, 102, 204)
    pdf.cell(0, 20, "Certificate of Completion", ln=True, align='C')

    pdf.set_font("Helvetica", '', 18)
    pdf.set_text_color(0, 0, 0)
    pdf.cell(0, 15, "This certifies that", ln=True, align='C')

    pdf.set_font("Helvetica", 'B', 22)
    pdf.cell(0, 18, participant_name, ln=True, align='C')

    pdf.set_font("Helvetica", '', 16)
    pdf.cell(0, 12, "has successfully completed the session:", ln=True, align='C')
    pdf.set_font("Helvetica", 'I', 18)
    pdf.cell(0, 14, session_title, ln=True, align='C')

    pdf.set_font("Helvetica", '', 14)
    pdf.cell(0, 10, f"Date: {date.strftime('%Y-%m-%d')} | Instructor: {instructor}", ln=True, align='C')
    pdf.ln(20)

    pdf.set_font("Helvetica", '', 12)
    pdf.cell(0, 10, "This certificate is awarded in recognition of the successful completion of the training session.", ln=True, align='C')
    pdf.cell(0, 8, "___________________________________________", ln=True, align='C')
    pdf.cell(0, 8, f"Signature of {instructor}", ln=True, align='C')

    return bytes(pdf.output(dest='S'))

def log_test_email(recipient, participant_name, session_title):
    log_file = "data/test_email_log.csv"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_entry = pd.DataFrame([{
        "Timestamp": timestamp,
        "Recipient": recipient,
        "Name": participant_name,
        "Session Title": session_title
    }])
    if os.path.exists(log_file):
        existing = pd.read_csv(log_file)
        updated = pd.concat([existing, new_entry], ignore_index=True)
    else:
        updated = new_entry
    updated.to_csv(log_file, index=False)
def send_certificate_email(recipient, pdf_data, session_title):
    logging.info(f"Sending certificate for {session_title} to {recipient}")
    msg = MIMEMultipart()
    msg["Subject"] = f"🎓 Certificate: {session_title}"
    msg["From"] = st.secrets["email"]["username"]
    msg["To"] = recipient

    body = MIMEText(f"Dear Participant,\n\nAttached is your certificate for the session: {session_title}.\n\nRegards,\nJessy Manager Team", "plain")
    msg.attach(body)

    attachment = MIMEApplication(pdf_data, _subtype="pdf")
    attachment.add_header("Content-Disposition", "attachment", filename=f"{session_title}.pdf")
    msg.attach(attachment)

    with smtplib.SMTP(st.secrets["email"]["smtp_server"], st.secrets["email"]["smtp_port"]) as server:
        server.starttls()
        server.login(st.secrets["email"]["username"], st.secrets["email"]["password"])
        server.send_message(msg)

def email_zip_to_instructor(session_title, instructor_email, zip_bytes):
    msg = EmailMessage()
    msg["Subject"] = f"📎 Certificate & Files: {session_title}"
    msg["From"] = st.secrets["email"]["username"]
    msg["To"] = instructor_email
    msg.set_content(
        f"Dear Instructor,\n\nPlease find attached the ZIP archive containing the certificate and uploaded materials for the session: {session_title}.\n\nRegards,\nJessy Manager Team"
    )

    msg.add_attachment(zip_bytes, maintype="application", subtype="zip", filename=f"{session_title.replace(' ', '_')}_bundle.zip")

    with smtplib.SMTP(st.secrets["email"]["smtp_server"], st.secrets["email"]["smtp_port"]) as server:
        server.starttls()
        server.login(st.secrets["email"]["username"], st.secrets["email"]["password"])
        server.send_message(msg)


def log_sent_zip(session_title, instructor_email):
    log_file = "data/session_email_log.csv"
    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    new_entry = pd.DataFrame([{
        "Timestamp": timestamp,
        "Session": session_title,
        "Recipient": instructor_email,
        "Status": "ZIP Sent"
    }])
    if os.path.exists(log_file):
        existing = pd.read_csv(log_file)
        updated = pd.concat([existing, new_entry], ignore_index=True)
    else:
        updated = new_entry
    updated.to_csv(log_file, index=False)

# === CERTIFICATE GENERATION + ZIP ===
if st.button("📜 Generate Certificates ZIP"):
    zip_buffer = BytesIO()
    with zipfile.ZipFile(zip_buffer, "w") as zip_file:
        total = len(filtered)
        progress = st.progress(0)
        previews = st.expander("📜 Preview Certificates Before Download")

        for idx, row in enumerate(filtered.iterrows(), 1):
            i, data = row
            session_title = data["Title"]
            date = data["Date"]
            instructor = data["Instructor"]
            email = data["Email"]

            cert_pdf = generate_certificate_pdf(session_title, date, instructor)
            st.download_button("📄 Download PDF", data=cert_pdf, mime="application/pdf")
            cert_filename = f"{session_title}.pdf".replace(" ", "_")

            zip_bytes = BytesIO()
            with zipfile.ZipFile(zip_bytes, "w") as session_zip:
                session_zip.writestr(f"{cert_filename}", cert_pdf)

                session_folder = os.path.join("uploads", session_title.replace(" ", "_"))
                if os.path.exists(session_folder):
                    for file_name in os.listdir(session_folder):
                        file_path = os.path.join(session_folder, file_name)
                        with open(file_path, "rb") as f:
                            session_zip.writestr(f"{file_name}", f.read())
            zip_bytes.seek(0)

            email_zip_to_instructor(session_title, email, zip_bytes.read())
            log_sent_zip(session_title, email)
            zip_file.writestr(f"certificates/{cert_filename}", cert_pdf)

            session_folder = f"Uploads/{session_title.replace(' ', '_')}"
            if os.path.exists(session_folder):
                for file_name in os.listdir(session_folder):
                    file_path = os.path.join(session_folder, file_name)
                    with open(file_path, "rb") as f:
                        zip_file.writestr(f"attachments/{session_title.replace(' ', '_')}/{file_name}", f.read())

            send_certificate_email(email, cert_pdf, session_title)

            with previews:
                st.markdown(f"**📝 {session_title}**")
                st.download_button("📄 Download PDF", data=cert_pdf, file_name=cert_filename, mime="application/pdf")
                b64_pdf = base64.b64encode(cert_pdf).decode("utf-8")
                html(f'<iframe width="100%" height="300" src="data:application/pdf;base64,{b64_pdf}" type="application/pdf"></iframe>', height=310)
            progress.progress(idx / total)
    zip_buffer.seek(0)
    st.download_button("📦 Download All Certificates + Attachments (ZIP)", data=zip_buffer, file_name="certificates_with_documents.zip", mime="application/zip")       

st.subheader("📬 Sent Session ZIP Logs")

ziplog_path = "data/session_email_log.csv"
if os.path.exists(ziplog_path):
    sent_zip_log = pd.read_csv(ziplog_path)
    st.dataframe(sent_zip_log, use_container_width=True)
    st.download_button("⬇️ Download ZIP Email Log", sent_zip_log.to_csv(index=False).encode(), "session_email_log.csv", "text/csv")
else:
    st.info("No ZIP emails sent yet.")

# === OPTIONAL EMAIL BULK SEND ===
if st.checkbox("📧 Email All Certificates After ZIP Generation"):
    for _, row in filtered.iterrows():
        session_title = row["Title"]
        date = row["Date"]
        instructor = row["Instructor"]
        email = row["Email"]
        cert_pdf = generate_certificate_pdf(session_title, date, instructor)
        send_certificate_email(email, cert_pdf, session_title)
        st.success(f"✅ Sent to {email}")

st.subheader("📤 Send Test Certificate to Custom Email")

with st.form("test_email_form"):
    test_email = st.text_input("📧 Recipient Email", placeholder="you@example.com")
    custom_name = st.text_input("🧑 Your Name (for certificate)", placeholder="John Doe")
    session_options = filtered["Title"].tolist()
    selected_title = st.selectbox("📘 Select Session Title", session_options)

    submitted = st.form_submit_button("🚀 Send Test Certificate")
    if submitted:
        try:
            session_row = filtered[filtered["Title"] == selected_title].iloc[0]
            cert_pdf = generate_certificate_pdf(
                session_row["Title"],
                session_row["Date"],
                session_row["Instructor"],
                participant_name=custom_name or "[Employee Name]"
            )
            send_certificate_email(test_email, cert_pdf, session_row["Title"])
            log_test_email(test_email, custom_name or "[Employee Name]", session_row["Title"])
            st.success(f"✅ Test certificate sent to {test_email}")
        except Exception as e:
            st.error(f"❌ Failed to send test certificate: {e}")

st.subheader("📄 Summary Email Log")

summary_log_path = "data/summary_log.csv"
if os.path.exists(summary_log_path):
    summary_df = pd.read_csv(summary_log_path, parse_dates=["Timestamp"])
    st.dataframe(summary_df, use_container_width=True)
    st.download_button(
        label="⬇️ Download Summary Log as CSV",
        data=summary_df.to_csv(index=False).encode("utf-8"),
        file_name="summary_log.csv",
        mime="text/csv"
    )
else:
    st.info("No summary emails sent yet.")

st.subheader("📄 Test Email Log")

log_path = "data/test_email_log.csv"

if os.path.exists(log_path):
    log_df = pd.read_csv(log_path, parse_dates=["Timestamp"])

    # === ATTACH SUPPORTING DOCUMENTS PER SESSION ===
st.subheader("🗂️ Attach Supporting Documents Per Session")

upload_session = st.selectbox("📘 Select Session", filtered["Title"].unique(), key="upload_select")

upload_dir = os.path.join("uploads", upload_session.replace(" ", "_"))
os.makedirs(upload_dir, exist_ok=True)

uploaded_files = st.file_uploader("📎 Upload Files (PDFs, PPTs, Images)", accept_multiple_files=True)

if uploaded_files:
    for file in uploaded_files:
        logging.info(f"Uploaded file {file.name} for session {upload_session}")
        with open(os.path.join(upload_dir, file.name), "wb") as f:
            f.write(file.read())
    st.success(f"✅ Uploaded {len(uploaded_files)} file(s) for session: {upload_session}")

# Display existing files
if os.path.exists(upload_dir):
    existing_files = os.listdir(upload_dir)
    if existing_files:
        st.markdown("📁 **Attached Files:**")
        for file_name in existing_files:
            file_path = os.path.join(upload_dir, file_name)
            col1, col2 = st.columns([5, 1])
            with col1:
                with open(file_path, "rb") as f:
                    st.download_button(label=f"📄 {file_name}", data=f, file_name=file_name)
            with col2:
                if st.button(f"❌ Delete", key=file_name):
                    os.remove(file_path)
                    st.warning(f"Deleted {file_name}")
                    st.rerun()
    else:
        st.info("No supporting documents uploaded yet for this session.")
else:
    st.info("No supporting folder exists yet.")


    # --- 🔍 Filters ---
    with st.expander("🔍 Filter Log", expanded=True):
        col1, col2 = st.columns(2)
        start = col1.date_input("Start Date", value=log_df["Timestamp"].min().date())
        end = col2.date_input("End Date", value=log_df["Timestamp"].max().date())
        recipient_filter = st.text_input("Filter by Email Address (optional)")

        filtered_log = log_df[
            (log_df["Timestamp"].dt.date >= start) &
            (log_df["Timestamp"].dt.date <= end)
        ]
        if recipient_filter:
            filtered_log = filtered_log[filtered_log["Recipient"].str.contains(recipient_filter, case=False)]
        if not filtered_log.empty:
            st.subheader("📊 Emails Sent per Day")

    # Group by date
            emails_per_day = filtered_log["Timestamp"].dt.date.value_counts().sort_index()
            chart_df = pd.DataFrame({
            "Date": emails_per_day.index,
            "Emails Sent": emails_per_day.values
            })

            fig_emails = px.bar(chart_df, x="Date", y="Emails Sent", title="📈 Daily Email Count")
            st.plotly_chart(fig_emails, use_container_width=True)

    # Pie Chart by Recipient
            recipient_counts = filtered_log["Recipient"].value_counts().reset_index()
            recipient_counts.columns = ["Recipient", "Count"]
            pie_fig = px.pie(recipient_counts, names="Recipient", values="Count", title="📬 Distribution of Emails Sent")
            st.plotly_chart(pie_fig, use_container_width=True)

            # NEW ➕ Cumulative Emails Over Time
            cum_df = filtered_log.copy()
            cum_df["Date"] = cum_df["Timestamp"].dt.date
            cum_df = cum_df.groupby("Date").size().cumsum().reset_index()
            cum_df.columns = ["Date", "Cumulative Emails"]
            fig_cum = px.line(cum_df, x="Date", y="Cumulative Emails", markers=True, title="📈 Cumulative Email Growth")
            st.plotly_chart(fig_cum, use_container_width=True)

            # NEW ➕ Emails Sent by Weekday
            weekday_df = filtered_log["Timestamp"].dt.day_name().value_counts().sort_index()
            weekday_chart = px.bar(
            x=weekday_df.index,
            y=weekday_df.values,
            labels={"x": "Weekday", "y": "Emails Sent"},
            title="📅 Emails Sent by Weekday"
            )
            st.plotly_chart(weekday_chart, use_container_width=True)

            if st.button("📄 Download & Email Summary to Admin"):
                with tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_bar, \
                    tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_pie, \
                    tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_cum, \
                    tempfile.NamedTemporaryFile(delete=False, suffix=".png") as temp_wday:

        # Save images
                    temp_bar.write(pio.to_image(fig_emails, format="png"))
                    temp_pie.write(pio.to_image(pie_fig, format="png"))
                    temp_cum.write(pio.to_image(fig_cum, format="png"))
                    temp_wday.write(pio.to_image(weekday_chart, format="png"))
                    for f in [temp_bar, temp_pie, temp_cum, temp_wday]: f.flush()

        # Generate PDF with ReportLab
                    pdf_path = "email_charts_summary.pdf"
                    doc = SimpleDocTemplate(pdf_path, pagesize=A4)
                    styles = getSampleStyleSheet()
                    elements = [
                        Paragraph("📊 Jessy Email Logs Summary", styles["Title"]),
                        Spacer(1, 12),
                        Paragraph("📈 Daily Email Count", styles["Heading2"]),
                        Image(temp_bar.name, width=500, height=300),
                        Spacer(1, 12),
                        Paragraph("🧁 Emails by Recipient", styles["Heading2"]),
                        Image(temp_pie.name, width=500, height=300),
                        Spacer(1, 12),
                        Paragraph("📈 Cumulative Email Growth", styles["Heading2"]),
                        Image(temp_cum.name, width=500, height=300),
                        Spacer(1, 12),
                        Paragraph("📅 Emails by Weekday", styles["Heading2"]),
                        Image(temp_wday.name, width=500, height=300)
                    ]
                    doc.build(elements)

        # Load PDF
                    with open(pdf_path, "rb") as f:
                        pdf_bytes = f.read()

        # Email
                    msg = EmailMessage()
                    msg["Subject"] = "📊 Jessy Email Report Summary"
                    msg["From"] = st.secrets["email"]["username"]
                    msg["To"] = custom_admin if custom_admin else st.secrets["email"]["admin"]
                    msg.set_content("Attached is the combined email charts summary report.")
                    msg.add_attachment(pdf_bytes, maintype="application", subtype="pdf", filename="email_charts_summary.pdf")

                    with smtplib.SMTP(st.secrets["email"]["smtp_server"], st.secrets["email"]["smtp_port"]) as server:
                        server.starttls()
                        server.login(st.secrets["email"]["username"], st.secrets["email"]["password"])
                        server.send_message(msg)

        # Log entry
                    log_file = "data/summary_log.csv"
                    timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
                    admin_email = custom_admin if custom_admin else st.secrets["email"]["admin"]
                    new_entry = pd.DataFrame([{
                        "Timestamp": timestamp,
                        "Recipient": admin_email,
                        "Report Type": "Combined Email Summary"
                    }])
                    if os.path.exists(log_file):
                        existing = pd.read_csv(log_file)
                        updated = pd.concat([existing, new_entry], ignore_index=True)
                    else:
                        updated = new_entry
                    updated.to_csv(log_file, index=False)

        # Confirm
                    st.success(f"✅ Report emailed to: {admin_email}")
                    st.download_button("⬇️ Download Combined Charts PDF", data=pdf_bytes, file_name="email_charts_summary.pdf", mime="application/pdf")


    # --- 📋 Display + Download ---
                    st.dataframe(filtered_log, use_container_width=True)

                    st.download_button(
                        label="⬇️ Download Filtered Log as CSV",
                        data=filtered_log.to_csv(index=False).encode("utf-8"),
                        file_name="filtered_test_email_log.csv",
                        mime="text/csv"
                    )

        else:
            st.info("No test email logs found yet.")