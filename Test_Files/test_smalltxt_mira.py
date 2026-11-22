import os
import sys
import secrets
import hashlib

# let Python find chacha20.py in the crypto folder
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "crypto"))
from chacha20 import chacha20_encrypt

INPUT_FILE = "Test_Files/small.txt"
ENCRYPTED_FILE = "Test_Files/small.enc"
DECRYPTED_FILE = "Test_Files/small_decrypted.txt"

# 1. read the original file as bytes
with open(INPUT_FILE, "rb") as f:
    data = f.read()

# 2. generate key and nonce
key = secrets.token_bytes(32)
nonce = secrets.token_bytes(12)

# 3. encrypt
ciphertext = chacha20_encrypt(key, nonce, data)

# 4. save nonce + ciphertext into the encrypted file
with open(ENCRYPTED_FILE, "wb") as f:
    f.write(nonce + ciphertext)

# 5. read the encrypted file back
with open(ENCRYPTED_FILE, "rb") as f:
    package = f.read()

# 6. split: first 12 bytes = nonce, rest = ciphertext
recv_nonce = package[:12]
recv_ciphertext = package[12:]

# 7. decrypt (same function, same key + received nonce)
recovered = chacha20_encrypt(key, recv_nonce, recv_ciphertext)

# 8. save the decrypted result
with open(DECRYPTED_FILE, "wb") as f:
    f.write(recovered)

# 9. compare and print results
print("original size  :", len(data), "bytes")
print("encrypted size :", len(package), "bytes (original + 12-byte nonce)")
print("decrypted size :", len(recovered), "bytes")
print("Round-trip OK  :", recovered == data)

# 10. compare SHA-256 hashes
original_hash = hashlib.sha256(data).hexdigest()
decrypted_hash = hashlib.sha256(recovered).hexdigest()
print("SHA-256 original :", original_hash)
print("SHA-256 decrypted:", decrypted_hash)
print("Hashes match     :", original_hash == decrypted_hash)