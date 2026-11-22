import os
import sys
import secrets
import hashlib

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "crypto"))
from chacha20 import chacha20_encrypt

INPUT_FILE = "Test_Files/small.txt"
SAVE_KEY = "Test_Files/small_secr.key"
SAVE_PACKAGE= "Test_Files/small_secr.enc"

# read the original file as bytes
with open(INPUT_FILE, "rb") as f: data = f.read()

# add SECR 
file_byte = b"SECR" + data

# generate key and nonce
key = secrets.token_bytes(32)
nonce = secrets.token_bytes(12)

with open(SAVE_KEY,"wb") as f: f.write(key)

#encrypt
ciphertext = chacha20_encrypt(key, nonce, file_byte)

package= nonce + ciphertext
print("Package length: ", len(package))
if len(package) !=12 + 4 + len(data):  raise SystemExit("ERROR: Package length is incorrect")
with open(SAVE_PACKAGE, "wb") as f: f.write(package)

#decrypt
decrypted = chacha20_encrypt(key, nonce, ciphertext)
if decrypted[:4] != b"SECR": raise SystemExit("ERROR: SECR not found after decrypting")
if decrypted[4:] != data: raise SystemExit("ERROR: decrypted data does not match small.txt")
print("Decrypt check: OK (SECR found, data matches)")

print("SHA-256:", hashlib.sha256(package).hexdigest())
print("Saved package to:", SAVE_PACKAGE)
print("Saved key to:", SAVE_KEY)

