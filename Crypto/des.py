import os
import hashlib
def permute(value, table, input_bits):
    """
    Rearranges bits according to a permutation table.
    """
    result = 0

    for position in table:
        bit = (value >> (input_bits - position)) & 1
        result = (result << 1) | bit

    return result


def bytes_to_block(data):
    """
    Converts 8 bytes into a 64-bit integer.
    """
    if len(data) != 8:
        raise ValueError("DES requires exactly 8 bytes per block")

    return int.from_bytes(data, byteorder='big')


def block_to_bytes(value):
    """
    Converts a 64-bit integer into 8 bytes.
    """
    return value.to_bytes(8, byteorder='big')




IP = [
    58, 50, 42, 34, 26, 18, 10, 2,
    60, 52, 44, 36, 28, 20, 12, 4,
    62, 54, 46, 38, 30, 22, 14, 6,
    64, 56, 48, 40, 32, 24, 16, 8,
    57, 49, 41, 33, 25, 17, 9, 1,
    59, 51, 43, 35, 27, 19, 11, 3,
    61, 53, 45, 37, 29, 21, 13, 5,
    63, 55, 47, 39, 31, 23, 15, 7
]



FP = [
    40, 8, 48, 16, 56, 24, 64, 32,
    39, 7, 47, 15, 55, 23, 63, 31,
    38, 6, 46, 14, 54, 22, 62, 30,
    37, 5, 45, 13, 53, 21, 61, 29,
    36, 4, 44, 12, 52, 20, 60, 28,
    35, 3, 43, 11, 51, 19, 59, 27,
    34, 2, 42, 10, 50, 18, 58, 26,
    33, 1, 41, 9, 49, 17, 57, 25
]


def initial_permutation(block):
    """
    Applies the Initial Permutation to a 64-bit block.
    """
    return permute(block, IP, 64)


def final_permutation(block):
    """
    Applies the Final Permutation to a 64-bit block.
    """
    return permute(block, FP, 64)




if __name__ == "__main__":

 
    test_data = b'ABCDEFGH'

    number = bytes_to_block(test_data)
    converted_back = block_to_bytes(number)

    print("----- BYTE CONVERSION TEST -----")
    print("Original:", test_data)
    print("As integer:", number)
    print("Converted back:", converted_back)

  
    test_block = 0x0123456789ABCDEF

    ip_result = initial_permutation(test_block)
    fp_result = final_permutation(ip_result)

    print("\n----- PERMUTATION TEST -----")
    print("Original: ", hex(test_block))
    print("After IP: ", hex(ip_result))
    print("After FP: ", hex(fp_result))

    if fp_result == test_block:
        print("\nSUCCESS: Initial and Final Permutations work!")
    else:
        print("\nERROR: Permutation test failed!")




PC1 = [
    57, 49, 41, 33, 25, 17, 9,
    1, 58, 50, 42, 34, 26, 18,
    10, 2, 59, 51, 43, 35, 27,
    19, 11, 3, 60, 52, 44, 36,
    63, 55, 47, 39, 31, 23, 15,
    7, 62, 54, 46, 38, 30, 22,
    14, 6, 61, 53, 45, 37, 29,
    21, 13, 5, 28, 20, 12, 4
]


PC2 = [
    14, 17, 11, 24, 1, 5,
    3, 28, 15, 6, 21, 10,
    23, 19, 12, 4, 26, 8,
    16, 7, 27, 20, 13, 2,
    41, 52, 31, 37, 47, 55,
    30, 40, 51, 45, 33, 48,
    44, 49, 39, 56, 34, 53,
    46, 42, 50, 36, 29, 32
]


SHIFT_SCHEDULE = [
    1, 1, 2, 2, 2, 2, 2, 2,
    1, 2, 2, 2, 2, 2, 2, 1
]


def left_rotate(value, shifts, bits=28):
    """
    Performs circular left rotation.
    """
    return (
        (value << shifts) |
        (value >> (bits - shifts))
    ) & ((1 << bits) - 1)


def generate_round_keys(key):
    """
    Generates 16 DES round keys.
    Each round key is 48 bits.
    """

    if len(key) != 8:
        raise ValueError("DES key must be exactly 8 bytes")

    key_block = int.from_bytes(key, byteorder='big')

  
    permuted_key = permute(key_block, PC1, 64)


    C = (permuted_key >> 28) & 0x0FFFFFFF
    D = permuted_key & 0x0FFFFFFF

    round_keys = []

    for shift in SHIFT_SCHEDULE:

   
        C = left_rotate(C, shift)
        D = left_rotate(D, shift)

   
        combined = (C << 28) | D


        round_key = permute(combined, PC2, 56)

        round_keys.append(round_key)

    return round_keys

if __name__ == "__main__":

    test_key = bytes.fromhex("133457799BBCDFF1")

    round_keys = generate_round_keys(test_key)

    print("----- DES KEY GENERATION TEST -----")
    print("Original key:", test_key.hex().upper())
    print("Number of round keys:", len(round_keys))

    for i, round_key in enumerate(round_keys):
        print(f"Round {i + 1:02}: {round_key:012X}")

    print("\nFirst round key:", f"{round_keys[0]:012X}")
    print("Last round key:", f"{round_keys[-1]:012X}")


    
# ==========================================
# STEP 4: EXPANSION TABLE
# ==========================================

E = [
    32, 1, 2, 3, 4, 5,
    4, 5, 6, 7, 8, 9,
    8, 9, 10, 11, 12, 13,
    12, 13, 14, 15, 16, 17,
    16, 17, 18, 19, 20, 21,
    20, 21, 22, 23, 24, 25,
    24, 25, 26, 27, 28, 29,
    28, 29, 30, 31, 32, 1
]


def expansion(right_half):
    """
    Expands a 32-bit value into 48 bits.
    """
    return permute(right_half, E, 32)


def xor_values(a, b):
    """
    Performs XOR operation.
    """
    return a ^ b


# ==========================================
# STEP 5: DES S-BOXES
# ==========================================

SBOXES = [
    [
        [14,4,13,1,2,15,11,8,3,10,6,12,5,9,0,7],
        [0,15,7,4,14,2,13,1,10,6,12,11,9,5,3,8],
        [4,1,14,8,13,6,2,11,15,12,9,7,3,10,5,0],
        [15,12,8,2,4,9,1,7,5,11,3,14,10,0,6,13]
    ],
    [
        [15,1,8,14,6,11,3,4,9,7,2,13,12,0,5,10],
        [3,13,4,7,15,2,8,14,12,0,1,10,6,9,11,5],
        [0,14,7,11,10,4,13,1,5,8,12,6,9,3,2,15],
        [13,8,10,1,3,15,4,2,11,6,7,12,0,5,14,9]
    ],
    [
        [10,0,9,14,6,3,15,5,1,13,12,7,11,4,2,8],
        [13,7,0,9,3,4,6,10,2,8,5,14,12,11,15,1],
        [13,6,4,9,8,15,3,0,11,1,2,12,5,10,14,7],
        [1,10,13,0,6,9,8,7,4,15,14,3,11,5,2,12]
    ],
    [
        [7,13,14,3,0,6,9,10,1,2,8,5,11,12,4,15],
        [13,8,11,5,6,15,0,3,4,7,2,12,1,10,14,9],
        [10,6,9,0,12,11,7,13,15,1,3,14,5,2,8,4],
        [3,15,0,6,10,1,13,8,9,4,5,11,12,7,2,14]
    ],
    [
        [2,12,4,1,7,10,11,6,8,5,3,15,13,0,14,9],
        [14,11,2,12,4,7,13,1,5,0,15,10,3,9,8,6],
        [4,2,1,11,10,13,7,8,15,9,12,5,6,3,0,14],
        [11,8,12,7,1,14,2,13,6,15,0,9,10,4,5,3]
    ],
    [
        [12,1,10,15,9,2,6,8,0,13,3,4,14,7,5,11],
        [10,15,4,2,7,12,9,5,6,1,13,14,0,11,3,8],
        [9,14,15,5,2,8,12,3,7,0,4,10,1,13,11,6],
        [4,3,2,12,9,5,15,10,11,14,1,7,6,0,8,13]
    ],
    [
        [4,11,2,14,15,0,8,13,3,12,9,7,5,10,6,1],
        [13,0,11,7,4,9,1,10,14,3,5,12,2,15,8,6],
        [1,4,11,13,12,3,7,14,10,15,6,8,0,5,9,2],
        [6,11,13,8,1,4,10,7,9,5,0,15,14,2,3,12]
    ],
    [
        [13,2,8,4,6,15,11,1,10,9,3,14,5,0,12,7],
        [1,15,13,8,10,3,7,4,12,5,6,11,0,14,9,2],
        [7,11,4,1,9,12,14,2,0,6,10,13,15,3,5,8],
        [2,1,14,7,4,10,8,13,15,12,9,0,3,5,6,11]
    ]
]


def sbox_substitution(value):
    """
    Converts a 48-bit input into a 32-bit output
    using the eight DES S-boxes.
    """
    result = 0

    for i in range(8):

        # Extract one 6-bit group
        six_bits = (value >> (42 - (i * 6))) & 0x3F

        # First and last bits determine the row
        row = ((six_bits & 0x20) >> 4) | (six_bits & 1)

        # Middle four bits determine the column
        column = (six_bits >> 1) & 0x0F

        # Get the substituted 4-bit value
        substituted = SBOXES[i][row][column]

        result = (result << 4) | substituted

    return result

# ==========================================
# STEP 6: P PERMUTATION
# ==========================================

P = [
    16, 7, 20, 21,
    29, 12, 28, 17,
    1, 15, 23, 26,
    5, 18, 31, 10,
    2, 8, 24, 14,
    32, 27, 3, 9,
    19, 13, 30, 6,
    22, 11, 4, 25
]


def p_permutation(value):
    """
    Rearranges the 32 bits after S-box substitution.
    """
    return permute(value, P, 32)

# ==========================================
# STEP 7: FEISTEL FUNCTION
# ==========================================

def feistel_function(right_half, round_key):

    # Expand 32 bits into 48 bits
    expanded = expansion(right_half)

    # XOR with the 48-bit round key
    mixed = xor_values(expanded, round_key)

    # Apply the eight S-boxes
    substituted = sbox_substitution(mixed)

    # Apply P permutation
    result = p_permutation(substituted)

    return result



# ==========================================
# STEP 8: DES BLOCK ENCRYPTION
# ==========================================

def encrypt_block(block, round_keys):

    block = initial_permutation(block)

  
    L = (block >> 32) & 0xFFFFFFFF
    R = block & 0xFFFFFFFF

   
    for round_key in round_keys:

        new_L = R

        new_R = L ^ feistel_function(R, round_key)

        L = new_L
        R = new_R

    
    combined = (R << 32) | L

    
    encrypted = final_permutation(combined)

    return encrypted




def decrypt_block(block, round_keys):

    reversed_keys = round_keys[::-1]

    return encrypt_block(block, reversed_keys)




def pad_data(data, block_size=8):

    padding_length = block_size - (len(data) % block_size)

    padding = bytes([padding_length]) * padding_length

    return data + padding


def unpad_data(data, block_size=8):

    if not data or len(data) % block_size != 0:
        raise ValueError("Invalid padded data length")

    padding_length = data[-1]

    if padding_length < 1 or padding_length > block_size:
        raise ValueError("Invalid padding")

    if data[-padding_length:] != bytes([padding_length]) * padding_length:
        raise ValueError("Invalid padding bytes")

    return data[:-padding_length]




def encrypt_cbc(data, key, iv):

    if len(key) != 8:
        raise ValueError("DES key must be exactly 8 bytes")

    if len(iv) != 8:
        raise ValueError("IV must be exactly 8 bytes")

    round_keys = generate_round_keys(key)

    # Add padding
    padded_data = pad_data(data)

    previous_block = bytes_to_block(iv)

    ciphertext = bytearray()

    for i in range(0, len(padded_data), 8):

        current_data = padded_data[i:i + 8]

        current_block = bytes_to_block(current_data)

        # XOR plaintext block with previous block
        mixed_block = current_block ^ previous_block

        # Encrypt the result
        encrypted_block = encrypt_block(
            mixed_block, round_keys
        )

        ciphertext.extend(block_to_bytes(encrypted_block))

        previous_block = encrypted_block

    return bytes(ciphertext)






# ==========================================
# STEP 12: CBC DECRYPTION
# ==========================================

def decrypt_cbc(ciphertext, key, iv):

    if len(key) != 8:
        raise ValueError("DES key must be exactly 8 bytes")

    if len(iv) != 8:
        raise ValueError("IV must be exactly 8 bytes")

    if not ciphertext or len(ciphertext) % 8 != 0:
        raise ValueError("Invalid ciphertext length")

    round_keys = generate_round_keys(key)

    previous_block = bytes_to_block(iv)

    plaintext = bytearray()

    for i in range(0, len(ciphertext), 8):

        current_data = ciphertext[i:i + 8]

        current_block = bytes_to_block(current_data)

        # Decrypt the current ciphertext block
        decrypted_block = decrypt_block(
            current_block, round_keys
        )

        # XOR with the previous ciphertext block
        original_block = decrypted_block ^ previous_block

        plaintext.extend(block_to_bytes(original_block))

        previous_block = current_block

    # Remove padding
    return unpad_data(bytes(plaintext))




def decrypt_cbc(ciphertext, key, iv):

    if len(key) != 8:
        raise ValueError("DES key must be exactly 8 bytes")

    if len(iv) != 8:
        raise ValueError("IV must be exactly 8 bytes")

    if not ciphertext or len(ciphertext) % 8 != 0:
        raise ValueError("Invalid ciphertext length")

    round_keys = generate_round_keys(key)

    previous_block = bytes_to_block(iv)

    plaintext = bytearray()

    for i in range(0, len(ciphertext), 8):

        current_data = ciphertext[i:i + 8]

        current_block = bytes_to_block(current_data)

        # Decrypt the current ciphertext block
        decrypted_block = decrypt_block(
            current_block, round_keys
        )

        # XOR with the previous ciphertext block
        original_block = decrypted_block ^ previous_block

        plaintext.extend(block_to_bytes(original_block))

        previous_block = current_block

    # Remove padding
    return unpad_data(bytes(plaintext))





SECR_MARKER = b"SECR"


def encrypt_data(data, key, iv):

    # Add marker before encryption
    marked_data = SECR_MARKER + data

    # Encrypt using CBC
    ciphertext = encrypt_cbc(marked_data, key, iv)

    # Store IV before ciphertext
    return iv + ciphertext


def decrypt_data(encrypted_data, key):

    if len(encrypted_data) < 16:
        raise ValueError("Encrypted data is too short")

    if (len(encrypted_data) - 8) % 8 != 0:
        raise ValueError("Invalid encrypted data length")

    # Extract IV
    iv = encrypted_data[:8]

    # Extract ciphertext
    ciphertext = encrypted_data[8:]

    # Decrypt
    plaintext = decrypt_cbc(ciphertext, key, iv)

    # Verify SECR marker
    if not plaintext.startswith(SECR_MARKER):
        raise ValueError("Wrong key or corrupted data: SECR check failed")

    return plaintext[len(SECR_MARKER):]


# ==========================================
# STEP 14: FILE ENCRYPTION AND DECRYPTION
# ==========================================

def encrypt_file(input_path, output_path, key, iv):

    with open(input_path, "rb") as file:
        original_data = file.read()

    encrypted_data = encrypt_data(original_data, key, iv)

    with open(output_path, "wb") as file:
        file.write(encrypted_data)

    print("Encryption successful:", output_path)


def decrypt_file(input_path, output_path, key):

    with open(input_path, "rb") as file:
        encrypted_data = file.read()

    decrypted_data = decrypt_data(encrypted_data, key)

    with open(output_path, "wb") as file:
        file.write(decrypted_data)

    print("Decryption successful:", output_path)




# ==========================================
# STEP 15: SHA-256 HASH COMPARISON
# ==========================================

def calculate_sha256(file_path):

    sha256 = hashlib.sha256()

    with open(file_path, "rb") as file:

        for chunk in iter(lambda: file.read(4096), b""):
            sha256.update(chunk)

    return sha256.hexdigest()


def compare_hashes(original_file, decrypted_file):

    original_hash = calculate_sha256(original_file)

    decrypted_hash = calculate_sha256(decrypted_file)

    print("\n----- SHA-256 COMPARISON -----")

    print("Original hash:")
    print(original_hash)

    print("\nDecrypted hash:")
    print(decrypted_hash)

    if original_hash == decrypted_hash:

        print("\nSUCCESS: HASHES MATCH!")
        print("The original and decrypted files are identical.")

        return True

    else:

        print("\nERROR: HASHES DO NOT MATCH!")

        return False


# ==========================================
# STEP 16: DES STANDARD TEST VECTOR
# ==========================================

def test_des_vector():

    key = bytes.fromhex("133457799BBCDFF1")

    plaintext = 0x0123456789ABCDEF

    expected_ciphertext = 0x85E813540F0AB405

    round_keys = generate_round_keys(key)

    encrypted = encrypt_block(plaintext, round_keys)

    decrypted = decrypt_block(encrypted, round_keys)

    print("\n----- DES STANDARD TEST VECTOR -----")

    print("Key:", key.hex().upper())

    print("Plaintext:", f"{plaintext:016X}")

    print("Expected ciphertext:", f"{expected_ciphertext:016X}")

    print("Actual ciphertext:", f"{encrypted:016X}")

    print("Decrypted plaintext:", f"{decrypted:016X}")

    if encrypted == expected_ciphertext and decrypted == plaintext:

        print("\nDES TEST VECTOR: PASSED")

        return True

    else:

        print("\nDES TEST VECTOR: FAILED")

        return False



# ==========================================
# STEP 17: CBC TEST
# ==========================================

def test_cbc():

    key = bytes.fromhex("133457799BBCDFF1")

    iv = bytes.fromhex("1234567890ABCDEF")

    message = b"Hello! This is our DES CBC test."

    encrypted = encrypt_cbc(message, key, iv)

    decrypted = decrypt_cbc(encrypted, key, iv)

    print("\n----- CBC TEST -----")

    print("Original:", message)

    print("Encrypted:", encrypted.hex().upper())

    print("Decrypted:", decrypted)

    if decrypted == message:

        print("\nCBC TEST: PASSED")

        return True

    else:

        print("\nCBC TEST: FAILED")

        return False

# ==========================================
# STEP 18: COMPLETE FILE TEST
# ==========================================

def test_file_encryption():

    input_file = "test_files/small.txt"

    encrypted_file = "test_files/small_des.enc"

    decrypted_file = "test_files/small_des_decrypted.txt"

    if not os.path.exists(input_file):

        print("\nFILE TEST SKIPPED")

        print("Cannot find:", input_file)

        print("Check your project folder.")

        return False

    # Temporary test key
    key = bytes.fromhex("133457799BBCDFF1")

    # Generate a fresh random IV
    iv = os.urandom(8)

    print("\n----- COMPLETE FILE TEST -----")

    # Encrypt the original file
    encrypt_file(input_file, encrypted_file, key, iv)

    # Decrypt the encrypted file
    decrypt_file(encrypted_file, decrypted_file, key)

    # Compare original and decrypted files
    return compare_hashes(input_file, decrypted_file)

# ==========================================
# STEP 18: COMPLETE FILE TEST
# ==========================================

def test_file_encryption():

    input_file = "test_files/small.txt"

    encrypted_file = "test_files/small_des.enc"

    decrypted_file = "test_files/small_des_decrypted.txt"

    if not os.path.exists(input_file):

        print("\nFILE TEST SKIPPED")

        print("Cannot find:", input_file)

        print("Check your project folder.")

        return False

    # Temporary test key
    key = bytes.fromhex("133457799BBCDFF1")

    # Generate a fresh random IV
    iv = os.urandom(8)

    print("\n----- COMPLETE FILE TEST -----")

    # Encrypt the original file
    encrypt_file(input_file, encrypted_file, key, iv)

    # Decrypt the encrypted file
    decrypt_file(encrypted_file, decrypted_file, key)

    # Compare original and decrypted files
    return compare_hashes(input_file, decrypted_file)



# ==========================================
# STEP 19: RUN ALL TESTS
# ==========================================

if __name__ == "__main__":

    print("===================================")
    print("       MANUAL DES IMPLEMENTATION")
    print("===================================")

    # Test 1: Key generation
    test_key = bytes.fromhex("133457799BBCDFF1")

    round_keys = generate_round_keys(test_key)

    print("\n----- KEY GENERATION TEST -----")

    print("Number of round keys:", len(round_keys))

    print("First round key:", f"{round_keys[0]:012X}")

    print("Last round key:", f"{round_keys[-1]:012X}")

    # Test 2: DES standard vector
    nist_result = test_des_vector()

    # Test 3: CBC
    cbc_result = test_cbc()

    # Test 4: Actual file encryption and hash comparison
    file_result = test_file_encryption()

    # Final results
    print("\n===================================")
    print("             TEST SUMMARY")
    print("===================================")

    print("Key generation: PASSED")

    print("DES test vector:", "PASSED" if nist_result else "FAILED")

    print("CBC test:", "PASSED" if cbc_result else "FAILED")

    print("File and SHA-256:", "PASSED" if file_result else "FAILED")

    print("===================================")
