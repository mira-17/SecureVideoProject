import secrets

MASK = 0xFFFFFFFF  # keep numbers at 32 bits


def rotl(x, n):
    # rotate a 32-bit number left by n bits
    return ((x << n) & MASK) | (x >> (32 - n))


def quarter_round(a, b, c, d):
    # mix 4 numbers using Add, Rotate, XOR (ARX)
    a = (a + b) & MASK; d ^= a; d = rotl(d, 16)
    c = (c + d) & MASK; b ^= c; b = rotl(b, 12)
    a = (a + b) & MASK; d ^= a; d = rotl(d, 8)
    c = (c + d) & MASK; b ^= c; b = rotl(b, 7)
    return a, b, c, d


def chacha20_block(key, counter, nonce):
    # 1. build the 4x4 state (16 words of 32 bits)
    state = [0x61707865, 0x3320646e, 0x79622d32, 0x6b206574]                   # constants
    state += [int.from_bytes(key[i:i+4], "little") for i in range(0, 32, 4)]    # 8 key words
    state += [counter]                                                         # 1 counter word
    state += [int.from_bytes(nonce[i:i+4], "little") for i in range(0, 12, 4)]  # 3 nonce words

    # 2. work on a copy
    x = state[:]

    # 3. 20 rounds = 10 x (column round + diagonal round)
    for _ in range(10):
        x[0], x[4], x[8],  x[12] = quarter_round(x[0], x[4], x[8],  x[12])
        x[1], x[5], x[9],  x[13] = quarter_round(x[1], x[5], x[9],  x[13])
        x[2], x[6], x[10], x[14] = quarter_round(x[2], x[6], x[10], x[14])
        x[3], x[7], x[11], x[15] = quarter_round(x[3], x[7], x[11], x[15])
        x[0], x[5], x[10], x[15] = quarter_round(x[0], x[5], x[10], x[15])
        x[1], x[6], x[11], x[12] = quarter_round(x[1], x[6], x[11], x[12])
        x[2], x[7], x[8],  x[13] = quarter_round(x[2], x[7], x[8],  x[13])
        x[3], x[4], x[9],  x[14] = quarter_round(x[3], x[4], x[9],  x[14])

    # 4. add the original state back, 5. turn 16 words into 64 bytes
    return b"".join(((x[i] + state[i]) & MASK).to_bytes(4, "little") for i in range(16))


def chacha20_encrypt(key, nonce, data, counter=0):
    # make keystream block by block (64 bytes each) and XOR with the data
    out = bytearray()
    for i in range(0, len(data), 64):
        keystream = chacha20_block(key, counter + i // 64, nonce)
        chunk = data[i:i+64]
        out += bytes(p ^ k for p, k in zip(chunk, keystream))
    return bytes(out)


if __name__ == "__main__":
    # quick demo: runs only when this file is run directly, not when imported
    key = secrets.token_bytes(32)    # Generate a random 256-bit key
    nonce = secrets.token_bytes(12)  # Generate a random 96-bit nonce

    text = b"Hello Secure Video Sharing"

    # encryption
    ciphertext = chacha20_encrypt(key, nonce, text)  # generate keystream, and XOR with plaintext to get ciphertext
    print("ciphertext = ", ciphertext.hex())

    package = nonce + ciphertext  # combine nonce and ciphertext to send to the receiver

    # decryption
    plaintext = chacha20_encrypt(key, nonce, ciphertext)  # same key + nonce -> same keystream, XOR again
    print("plaintext = ", plaintext.decode())

    # check if the decrypted plaintext is same as original plaintext
    if plaintext == text:
        print("Decryption successful: The decrypted plaintext matches the original plaintext")
    else:
        print("Decryption failed: The decrypted plaintext does not match the original plaintext")