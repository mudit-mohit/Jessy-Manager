import os
import base64
import secrets
from pysqlcipher3 import dbapi2 as sqlite

# Generate or load a proper 256-bit key
def get_encryption_key():
    key_file = "encryption.key"
    if not os.path.exists(key_file):
        key = secrets.token_bytes(32)  
        with open(key_file, 'wb') as f:
            f.write(base64.b64encode(key))
        os.chmod(key_file, 0o600)
        print(f"New encryption key created: {key_file}")
    with open(key_file, 'rb') as f:
        key = base64.b64decode(f.read())
    return key.hex()

def get_secure_connection():

    conn = sqlite.connect("secure_auditor.db")
    key = get_encryption_key()
    conn.execute(f"PRAGMA key='x\"{key}\"';")
    return conn

if __name__ == "__main__":
    key = get_encryption_key()
    print("Encryption key is ready")
    print(f"Key file exists: {os.path.exists('encryption.key')}")