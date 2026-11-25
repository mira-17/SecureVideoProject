import os
import sys
import hashlib
import time

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from main import hide_files, recover_files

algorithms = ["rc4", "des", "chacha20"]
files = ["Test_Files/small.txt", "Test_Files/medium.txt", "Test_Files/large.bin"]

key_path = "Keys/integration_test.key"
output_path = "Test_Files/integration_recovered.bin"


def file_hash(path):
    with open(path, "rb") as f: return hashlib.sha256(f.read()).hexdigest()


results = []

for algorithm in algorithms:
    for input_path in files:
        name = os.path.basename(input_path)
        print("Testing", algorithm, "+", name, "...")

        start = time.time()
        hide_files(input_path, algorithm, key_path)
        recover_files(output_path, key_path)
        seconds = time.time() - start

        same = file_hash(input_path) == file_hash(output_path)
        print("  hash match:", same, f"({seconds:.1f} s)")
        results.append((algorithm, name, same))

os.remove(key_path)
os.remove(output_path)

print("\n========== SUMMARY ==========")
for algorithm, name, same in results:
    print(f"{algorithm:<10}{name:<12}{'PASS' if same else 'FAIL'}")

passed = sum(1 for r in results if r[2])
print(f"\n{passed}/9 combinations passed")