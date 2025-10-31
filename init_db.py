import sqlite3
import pandas as pd
from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key

# Connect
conn = sqlite.connect("secure_auditor.db")
key = get_encryption_key()
conn.execute(f"PRAGMA key='x\"{key}\"';")
cursor = conn.cursor()

# Create Regulations Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS regulations (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    section TEXT,
    clause TEXT,
    title TEXT,
    description TEXT,
    category TEXT,
    reference_link TEXT
)
""")

# Create Audit Checklist Table
cursor.execute("""
CREATE TABLE IF NOT EXISTS audit_checklist (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    audit_area TEXT,
    question TEXT,
    compliant TEXT,
    remarks TEXT
)
""")

cursor.execute("""
CREATE TABLE IF NOT EXISTS training_sessions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    date TEXT,
    title TEXT,
    status TEXT,
    instructor TEXT,
    email TEXT
)
""")
# Load CSV into the table
training_df = pd.read_csv("data/mock_training_drills.csv")
training_df.to_sql("training_sessions", conn, if_exists="replace", index=False)

# ---- Load CSVs into DB ----
reg_df = pd.read_csv("data/mock_regulation_data.csv")
audit_df = pd.read_csv("data/mock_audit_checklist.csv")

reg_df.to_sql("regulations", conn, if_exists="replace", index=False)
audit_df.to_sql("audit_checklist", conn, if_exists="replace", index=False)

conn.commit()
conn.close()
print("✅ Database initialized and seeded from CSVs")