from Crypto.Cipher import ChaCha20
import secrets

INPUT_FILE = "Test_Files/small.txt"
ENCRYPTED_FILE = "Test_Files/small.enc"
DECRYPTED_FILE = "Test_Files/small_decrypted.txt"

# 1. read the original file as bytes
with open(INPUT_FILE, "rb") as f: data = f.read()

# 2. generate key and nonce
key = secrets.token_bytes(32)
nonce = secrets.token_bytes(12)

# 3. encrypt
cipher = ChaCha20.new(key=key, nonce=nonce)
ciphertext = cipher.encrypt(data)

# 4. save nonce + ciphertext into the encrypted file
with open(ENCRYPTED_FILE, "wb") as f: f.write(nonce + ciphertext)

# 5. read the encrypted file back
with open(ENCRYPTED_FILE, "rb") as f: package = f.read()

# 6. split: first 12 bytes = nonce, rest = ciphertext
recv_nonce = package[:12]
recv_ciphertext = package[12:]

# 7. decrypt with a new cipher (same key + received nonce)
decipher = ChaCha20.new(key=key, nonce=recv_nonce)
recovered = decipher.decrypt(recv_ciphertext)

# 8. save the decrypted result
with open(DECRYPTED_FILE, "wb") as f: f.write(recovered)

# 9. compare and print results
print("original size  :", len(data), "bytes")
print("encrypted size :", len(package), "bytes (original + 12-byte nonce)")
print("decrypted size :", len(recovered), "bytes")
print("Round-trip OK  :", recovered == data)

import hashlib

original_hash = hashlib.sha256(data).hexdigest()
decrypted_hash = hashlib.sha256(recovered).hexdigest()

print("SHA-256 original :", original_hash)
print("SHA-256 decrypted:", decrypted_hash)
print("Hashes match     :", original_hash == decrypted_hash)