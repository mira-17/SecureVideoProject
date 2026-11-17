from Crypto.Cipher import ChaCha20

import secrets

key = secrets.token_bytes(32)  # Generate a random 256-bit key
nonce= secrets.token_bytes(12)  # Generate a random 96-bit nonce

text= b"Hello Secure Video Sharing"

#encryption 
cipher= ChaCha20.new (key=key, nonce=nonce) # set up cipher state with key and nonce
ciphertext= cipher.encrypt(text) #generate keystream, and XOR with plaintext to get ciphertext
print("ciphertext = ", ciphertext.hex())

package= nonce + ciphertext #combine nonce and ciphertext to send to the receiver

#decryption
plain= ChaCha20.new(key = key, nonce = nonce) # generate the same keystream using the same key and nonce
plaintext= plain.decrypt(ciphertext) 
print("plaintext = ", plaintext.decode())

#check if the decrypted plaintext is same as original plaintext
if plaintext == text:
        print("Decryption successful: The decrypted plaintext matches the original plaintext")

else:
        print("Decryption failed: The decrypted plaintext does not match the original plaintext")