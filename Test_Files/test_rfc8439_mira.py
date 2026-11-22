import os
import sys

# let Python find chacha20.py in the crypto folder
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "crypto"))
from chacha20 import chacha20_block, chacha20_encrypt

key = bytes(range(32))   # 00 01 02 ... 1f

# Test 1: block function, RFC 8439 Section 2.3.2
block_nonce = bytes.fromhex("000000090000004a00000000")
block_expected = bytes.fromhex(
    "10f1e7e4d13b5915500fdd1fa32071c4c7d1f4c733c068030422aa9ac3d46c4e"
    "d2826446079faa0914c2d705d98b02a2b5129cd1de164eb9cbd083e8a2503c4e"
)
block = chacha20_block(key, 1, block_nonce)
print("Block function matches RFC 8439 (2.3.2):", block == block_expected)

# Test 2: encryption, RFC 8439 Section 2.4.2
nonce = bytes.fromhex("000000000000004a00000000")
plaintext = b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it."
expected = bytes.fromhex(
    "6e2e359a2568f98041ba0728dd0d6981e97e7aec1d4360c20a27afccfd9fae0b"
    "f91b65c5524733ab8f593dabcd62b3571639d624e65152ab8f530c359f0861d8"
    "07ca0dbf500d6a6156a38e088a22b65e52bc514d16ccf806818ce91ab7793736"
    "5af90bbf74a35be6b40b8eedf2785e42874d"
)
ciphertext = chacha20_encrypt(key, nonce, plaintext, counter=1)   # RFC example starts at counter 1
print("ciphertext =", ciphertext.hex())
print("Encryption matches RFC 8439 (2.4.2):", ciphertext == expected)