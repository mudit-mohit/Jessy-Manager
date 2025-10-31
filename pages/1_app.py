import streamlit as st
import pandas as pd
import plotly.express as px
import io
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Image
from reportlab.lib.pagesizes import landscape, A4
from reportlab.lib.styles import getSampleStyleSheet
import tempfile
import matplotlib.pyplot as plt
from matplotlib.backends.backend_agg import FigureCanvasAgg as FigureCanvas
import random
from datetime import datetime, timedelta
from prophet import Prophet

# Load data
df = pd.read_csv("mock_incident_table.csv", parse_dates=["date"])
df["date"] = pd.to_datetime(df["date"], errors="coerce")

st.set_page_config(page_title="Jessy Manager - Predictive Analyst", layout="wide")
st.title("🧠 Jessy Manager - Predictive Analyst")
st.markdown("Track and visualize incident patterns and root causes.")

# Sidebar filters
st.sidebar.header("📂 Filters")
date_range = st.sidebar.date_input("Date Range", [df["date"].min(), df["date"].max()])
location = st.sidebar.multiselect("Location", df["location"].unique(), default=list(df["location"].unique()))
severity = st.sidebar.multiselect("Severity", df["severity"].unique(), default=list(df["severity"].unique()))
st.sidebar.markdown("### 🧪 Add Test Incident")
if st.sidebar.button("➕ Add Random Incident"):
    new_incident = {
        "incident_id": len(df) + 1,
        "date": pd.Timestamp(datetime.now()),
        "location": random.choice(df["location"].unique()),
        "type": random.choice(df["type"].unique()),
        "severity": random.choice(df["severity"].unique()),
        "status": random.choice(["Open", "Closed"]),
        "root_cause": random.choice(df["root_cause"].unique()),
        "remarks": "Auto-generated test entry"
    }

    # Append new row to the dataframe
    df = pd.concat([df, pd.DataFrame([new_incident])], ignore_index=True)
    df["date"] = pd.to_datetime(df["date"], errors="coerce")
    # Save to CSV (overwrite)
    df.to_csv("mock_incident_table.csv", index=False)

    st.success("✅ Test incident added successfully!")
# Apply filters
start_date = pd.Timestamp(date_range[0])
end_date = pd.Timestamp(date_range[1])

mask = (
    (df["date"] >= start_date) &
    (df["date"] <= end_date) &
    (df["location"].isin(location)) &
    (df["severity"].isin(severity))
)
filtered = df[mask]
st.subheader("📌 Summary Metrics")

col1, col2, col3 = st.columns(3)
col1.metric("Total Incidents", len(filtered))
col2.metric("High Severity", (filtered["severity"] == "High").sum())
col3.metric("Open Incidents", (filtered["status"] == "Open").sum())

# Export section
st.sidebar.markdown("### 📤 Export Filtered Data")

csv = filtered.to_csv(index=False).encode('utf-8')
st.sidebar.download_button(
    label="⬇️ Download CSV",
    data=csv,
    file_name="filtered_incidents.csv",
    mime='text/csv'
)

excel_buffer = io.BytesIO()
with pd.ExcelWriter(excel_buffer, engine='xlsxwriter') as writer:
    filtered.to_excel(writer, index=False, sheet_name='Incidents')
excel_buffer.seek(0)
st.sidebar.download_button(
    label="⬇️ Download Excel",
    data=excel_buffer,
    file_name="filtered_incidents.xlsx",
    mime='application/vnd.openxmlformats-officedocument.spreadsheetml.sheet'
)

# Chart 1: Incident Type Distribution
st.subheader("📊 Incident Types Distribution")
fig1 = px.histogram(filtered, x="type", color="severity", barmode="group", title="Distribution by Type and Severity")
st.plotly_chart(fig1, use_container_width=True)

# Chart 2: Monthly Trend
st.subheader("📅 Monthly Incident Trend")
monthly = filtered.groupby(filtered["date"].dt.to_period("M")).size().reset_index(name="incidents")
monthly["date"] = monthly["date"].dt.to_timestamp()
fig2 = px.line(monthly, x="date", y="incidents", markers=True, title="Monthly Incident Count")
st.plotly_chart(fig2, use_container_width=True)

# Chart 3: Root Cause
if "root_cause" in filtered.columns:
    st.subheader("💥 Root Cause Breakdown")
    fig3 = px.pie(filtered, names="root_cause", hole=0.4, title="Root Cause Distribution")
    st.plotly_chart(fig3, use_container_width=True)

# Chart 4: Status Count
if "status" in filtered.columns:
    st.subheader("📌 Status Count")
    fig4 = px.histogram(filtered, x="status", color="status", title="Incident Status Overview")
    st.plotly_chart(fig4, use_container_width=True)

st.subheader("🔮 Incident Forecast (Next 3 Months)")

forecast_df = filtered.groupby(filtered["date"].dt.to_period("D")).size().reset_index(name="incidents")
forecast_df["ds"] = forecast_df["date"].dt.to_timestamp()
forecast_df["y"] = forecast_df["incidents"]

if len(forecast_df) > 5:
    model = Prophet(daily_seasonality=True, yearly_seasonality= True)
    model.fit(forecast_df[["ds", "y"]])

    future = model.make_future_dataframe(periods=90)  # 90 days ~ 3 months
    forecast = model.predict(future)

    # Plot forecast
    fig_forecast = px.line(forecast, x="ds", y="yhat", title="Predicted Incident Trend (Next 3 Months)")
    fig_forecast.add_scatter(x=forecast["ds"], y=forecast["yhat_upper"], mode="lines", line=dict(width=0), name="Upper")
    fig_forecast.add_scatter(x=forecast["ds"], y=forecast["yhat_lower"], mode="lines", line=dict(width=0), name="Lower", fill='tonexty')
    st.plotly_chart(fig_forecast, use_container_width=True)

    # Highlight key insight
    next_month = forecast[forecast["ds"] > forecast_df["ds"].max()].head(30)
    avg_pred = next_month["yhat"].mean()
    st.info(f"📈 Average predicted incidents for next 30 days: **{avg_pred:.1f}**")

else:
    st.warning("⚠️ Not enough data for forecasting. Add more incidents to generate predictions.")

def generate_summary_pdf(filtered_df):
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(buffer, pagesize=landscape(A4))
    styles = getSampleStyleSheet()
    elements = []

    elements.append(Paragraph("📊 Jessy Manager - Incident Summary Report", styles["Title"]))
    elements.append(Spacer(1, 20))

    # Summary stats
    total = len(filtered_df)
    type_counts = filtered_df['type'].value_counts().to_dict()
    severity_counts = filtered_df['severity'].value_counts().to_dict()
    location_counts = filtered_df['location'].value_counts().to_dict()

    summary = f"""
    <b>Total Incidents:</b> {total}<br/>
    <b>Types:</b> {type_counts}<br/>
    <b>Severity:</b> {severity_counts}<br/>
    <b>Locations:</b> {location_counts}
    """
    elements.append(Paragraph(summary, styles["Normal"]))
    elements.append(Spacer(1, 20))

    # Convert Plotly to Matplotlib fallback for report (simplified)
    def plot_and_save(fig, title):
        figfile = tempfile.NamedTemporaryFile(delete=False, suffix='.png')
        fig.write_image(figfile.name, format='png', width=800, height=500)
        return figfile.name

    chart_paths = [
        plot_and_save(fig1, "Incident Type Distribution"),
        plot_and_save(fig2, "Monthly Trend"),
        plot_and_save(fig3, "Root Cause Breakdown") if "root_cause" in filtered.columns else None,
        plot_and_save(fig4, "Status Count") if "status" in filtered.columns else None,
    ]

    for path in chart_paths:
        if path:
            elements.append(Image(path, width=700, height=400))
            elements.append(Spacer(1, 20))

    doc.build(elements)
    buffer.seek(0)
    return buffer

# 🎯 PDF Export Button
if not filtered.empty:
    st.markdown("### 🧾 Export Full PDF Summary Report")
    pdf_buffer = generate_summary_pdf(filtered)
    st.download_button(
        label="📥 Download PDF Summary",
        data=pdf_buffer,
        file_name="incident_summary_report.pdf",
        mime="application/pdf"
    )