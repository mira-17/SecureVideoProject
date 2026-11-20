def key_scheduling_algorithm(key):#shuffling the 256 numbers based on the key
       
    key_length = len(key)
    S = list(range(256)) 
    j = 0
    
    for i in range(256):
        j = (j + S[i] + key[i % key_length]) % 256
        S[i], S[j] = S[j], S[i] 
    return S 

def pseudo_random_generator_algorithm(S):#it keeps swapping the numbers until we are done encrypting
    i = 0
    j = 0
    while True:
        i = (i + 1) % 256
        j = (j + S[i]) % 256
        S[i], S[j] = S[j], S[i] 
        
        # The keystream byte is S[(S[i] + S[j]) % 256]
        K = S[(S[i] + S[j]) % 256]
        yield K # so we can keep track of the byte we gave 

def rc4_crypt(data, key): # FIXED NAME to match test file
    
    #Encrypts or decrypts data using RC4.
    #(Encryption and decryption are the same operation).
   
    S = key_scheduling_algorithm(key)
    keystream = pseudo_random_generator_algorithm(S)
    
    # We XOR each byte of the data with the keystream
    result = bytearray()
    for byte in data:
        result.append(byte ^ next(keystream))
        
    return bytes(result)