from Keys.keys import generate_key    
from Crypto.rc4 import rc4_crypt           
from Crypto import des                   
from Crypto.chacha20 import chacha20_encrypt  
from Video.embed import embed               
from Video.extract import extract_data      
import secrets


def encrypt_package(algorithm, data, key):
    if algorithm == "rc4":
        alg_id = rc4_crypt(b"SECR" + data, key)
        return 1, alg_id

    elif algorithm =="des":
        iv = secrets.token_bytes(8)
        alg_id = des.encrypt_data(data, key, iv)
        return 2, alg_id
    
    elif algorithm == "chacha20":
        nonce = secrets.token_bytes(12)
        alg_id = nonce + chacha20_encrypt(key,nonce, b"SECR" + data)
        return 3, alg_id

    else:
        raise ValueError("Unknown algorithm")


def decrypt_package(algorithm_id, alg_id, key):
    if algorithm_id == 1:
        data = rc4_crypt(alg_id, key)

    elif algorithm_id == 2:
        try:     
            return des.decrypt_data(alg_id, key)
        except ValueError:
            raise ValueError("Incorrect key or corrupted data")

    elif algorithm_id == 3:
        nonce = alg_id[:12]
        data = chacha20_encrypt(key, nonce, alg_id[12:])

    else:
        raise ValueError("Unknown algorithm")

    if data[:4] != b"SECR":
        raise ValueError("Incorrect key or corrupted data")
    return data[4:]


def hide_files(input_path, algorithm, key_path):
    with open(input_path, "rb") as f: data = f.read() 
    key = generate_key(algorithm)
    algorithm_id, alg_id = encrypt_package(algorithm, data, key)
    embed("Videos/lossless.avi", algorithm_id, alg_id, "Videos/stego.avi")
    with open(key_path, "wb") as f: f.write(key)


def recover_files(output_path, key_path):
    with open(key_path, "rb") as f: key = f.read()
    algorithm_id, alg_id = extract_data("Videos/stego.avi")
    decrypted = decrypt_package(algorithm_id, alg_id, key)
    with open(output_path, "wb") as f : f.write(decrypted)


if __name__ == "__main__":
    test_files = {"small": "Test_Files/small.txt",
                  "medium": "Test_Files/medium.txt",
                  "large": "Test_Files/large.bin",
                 }
    key_files = {"rc4": "Keys/rc4.key",
                 "des": "Keys/des.key",
                 "chacha20": "Keys/chacha20.key",
                }
    recovered_files = {"small": "Test_Files/recovered_small.txt",
                       "medium": "Test_Files/recovered_medium.txt",
                       "large": "Test_Files/recovered_large.bin",
                      }

    while True:
        print("\n1) Hide a file")
        print("2) Recover a file")
        print("3) Exit")
        choice = input("Choose (1, 2, or 3): ").strip()

        try:
            if choice == "1":
                name = input("File to hide (small / medium / large): ").strip().lower()
                if name not in test_files:
                    print("Please type small, medium or large")
                    continue
                input_path = test_files[name]  
                
                algorithm = input("Algorithm (rc4 / des / chacha20): ").strip().lower()
                if algorithm not in key_files:
                    print("Please type rc4, des or chacha20")
                    continue
                key_path = key_files[algorithm]

                print("Hiding, please wait...")
                hide_files(input_path, algorithm, key_path)
                print("Done! Hidden in Videos/stego.avi")
                print("Key saved to:", key_path)

            elif choice == "2":
                name = input("Which key? (rc4 / des / chacha20): ").strip().lower()
                if name not in key_files:
                    print("Please type rc4, des or chacha20")
                    continue
                key_path = key_files[name] 
                
                which = input("Which file are you recovering? (small / medium / large): ").strip().lower()
                if which not in recovered_files:
                    print("Please type small, medium or large")
                    continue
                output_path = recovered_files[which]

                print("Recovering, please wait...")
                recover_files(output_path, key_path)
                print("Done! Saved to:", output_path)

            elif choice == "3":
                print("Bye!")
                break

            else:
                print("Please type 1, 2 or 3")

        except FileNotFoundError as e:
            print("Error: file not found:", e.filename)
        except Exception as e:
            print("Error:", e)