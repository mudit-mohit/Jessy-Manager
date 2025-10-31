import sqlite3
from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key
import os
from datetime import datetime

def backup_database():
    conn = sqlite.connect("secure_auditor.db")
    key = get_encryption_key()
    conn.execute(f"PRAGMA key='x\"{key}\"';")
    backup_file = f"backups/secure_auditor_backup_{datetime.now().strftime('%Y-%m-%d_%H-%M-%S')}.db"
    os.makedirs("backups", exist_ok=True)
    conn.execute(f"VACUUM INTO '{backup_file}'")
    conn.close()
    os.chmod(backup_file, 0o600)
    print(f"Backup created: {backup_file}")

def cleanup_old_backups(days=30):
    for file in os.listdir("backups"):
        file_path = os.path.join("backups", file)
        if os.path.isfile(file_path):
            file_age = (datetime.now() - datetime.fromtimestamp(os.path.getmtime(file_path))).days
            if file_age > days:
                os.remove(file_path)
                print(f"Deleted old backup: {file_path}")

if __name__ == "__main__":
    backup_database()