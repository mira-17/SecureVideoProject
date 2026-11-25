import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from main import encrypt_package, decrypt_package
from Keys.keys import generate_key

with open("Test_Files/small.txt", "rb") as f:data = f.read()

for algorithm in ["rc4", "des", "chacha20"]:
    key = generate_key(algorithm)
    algorithm_id, alg_id = encrypt_package(algorithm, data, key)
    recovered = decrypt_package(algorithm_id, alg_id, key)
    print(algorithm, recovered == data)

    wrong_key = generate_key(algorithm)
    try:
        decrypt_package(algorithm_id, alg_id, wrong_key)
        print(algorithm, "Wrong key NOT caught")
    except ValueError as e:
        print(algorithm, "Wrong key caught:", e)