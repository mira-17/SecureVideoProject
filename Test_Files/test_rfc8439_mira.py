from Crypto.Cipher import ChaCha20

# Official test values from RFC 8439, Section 2.4.2
key = bytes(range(32))   # 00 01 02 ... 1f
nonce = bytes.fromhex("000000000000004a00000000")
plaintext = b"Ladies and Gentlemen of the class of '99: If I could offer you only one tip for the future, sunscreen would be it."

expected = bytes.fromhex(
    "6e2e359a2568f98041ba0728dd0d6981e97e7aec1d4360c20a27afccfd9fae0b"
    "f91b65c5524733ab8f593dabcd62b3571639d624e65152ab8f530c359f0861d8"
    "07ca0dbf500d6a6156a38e088a22b65e52bc514d16ccf806818ce91ab7793736"
    "5af90bbf74a35be6b40b8eedf2785e42874d"
)

# encrypt
cipher = ChaCha20.new(key=key, nonce=nonce)
cipher.seek(64)   # RFC example starts at block counter 1 (PyCryptodome starts at 0)
ciphertext = cipher.encrypt(plaintext)

# compare with the official result
print("ciphertext =", ciphertext.hex())
print("Matches RFC 8439:", ciphertext == expected)