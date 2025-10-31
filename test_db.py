from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key

conn = sqlite.connect("secure_auditor.db")
key = get_encryption_key()
conn.execute(f"PRAGMA key='x\"{key}\"';")
cursor = conn.cursor()
cursor.execute("SELECT * FROM regulations")
print(cursor.fetchall())
conn.close()