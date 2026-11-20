import sys
import os
import hashlib

# 1. Tell Python to look one folder UP (the SecureVideoProject folder)
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from Keys.keys import generate_key 
from Crypto.rc4 import rc4_crypt

def get_hash(data):
    return hashlib.sha256(data).hexdigest() 

# List of all the files we need to test
test_files = [
    "Test_Files/small.txt",
    "Test_Files/medium.txt",
    "Test_Files/large.bin"
]

print("Starting RC4 Tests...\n")

for file_path in test_files:
    print(f"--- Testing: {file_path} ---")
     
    # Read the file
    with open(file_path, "rb") as f:
        original_data = f.read()
        
    # Generate key
    key = generate_key("rc4")
    
    # Encrypt
    ciphertext = rc4_crypt(original_data, key)
    
    # Decrypt
    decrypted_data = rc4_crypt(ciphertext, key)
    
    # Check hashes
    original_hash = get_hash(original_data)
    decrypted_hash = get_hash(decrypted_data)
    print(f"\nOriginal Hash:  {original_hash}")
    print(f"Decrypted Hash: {decrypted_hash}")
    
    if original_hash == decrypted_hash:
        print(f"✅ SUCCESS: {file_path} worked perfectly!\n")
    else:
        print(f"❌ FAILED: {file_path} was corrupted.\n")