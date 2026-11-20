import secrets

def generate_key(algorithm):
    
    algorithm = algorithm.lower() #lower case
    
    if algorithm == "rc4":
        return secrets.token_bytes(16)  # 128-bit key
    elif algorithm == "des":
        return secrets.token_bytes(8)   # 64-bit key (56-bit + 8 parity)
    elif algorithm == "chacha20":
        return secrets.token_bytes(32)  # 256-bit key
    else:
        raise ValueError("Unknown algorithm") 


if __name__ == "__main__":
    print("RC4 Key:", generate_key("rc4").hex())
    print("DES Key:", generate_key("des").hex())
    print("ChaCha20 Key:", generate_key("chacha20").hex())