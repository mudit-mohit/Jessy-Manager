import sqlite3
from pysqlcipher3 import dbapi2 as sqlite
from AES_256 import get_encryption_key
import os
import logging

logging.basicConfig(filename='restore.log', level=logging.INFO, format='%(asctime)s - %(message)s')

def restore_database(backup_file):
    if not os.path.exists(backup_file):
        print(f"Backup file {backup_file} not found")
        logging.error(f"Backup file {backup_file} not found")
        return
    try:
        if os.path.exists("secure_auditor.db"):
            os.remove("secure_auditor.db")
            logging.info("Existing secure_auditor.db removed")
        conn = sqlite.connect("secure_auditor.db")
        key = get_encryption_key()
        conn.execute(f"PRAGMA key='x\"{key}\"';")
        conn.execute(f"VACUUM INTO 'temp.db'")
        conn.close()
        os.rename(backup_file, "secure_auditor.db")
        os.chmod("secure_auditor.db", 0o600)
        print(f"Database restored from {backup_file}")
        logging.info(f"Database restored from {backup_file}")
    except Exception as e:
        print(f"Restore failed: {str(e)}")
        logging.error(f"Restore failed: {str(e)}")

if __name__ == "__main__":
    import sys
    if len(sys.argv) != 2:
        print("Usage: python restore_db.py <backup_file>")
    else:
        restore_database(sys.argv[1])