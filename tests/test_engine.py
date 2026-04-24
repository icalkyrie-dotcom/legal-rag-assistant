# test_engine.py

from query.engine import query, print_response

print("\n>>> TEST 1: Pertanyaan faktual")
result = query("Siapa saja pemegang saham PT Neusoft Medical Systems Indonesia dan berapa porsi kepemilikan sahamnya?")
print_response(result)

print("\n>>> TEST 2: Pertanyaan tentang pengurus")
result = query("Siapa yang menjabat sebagai Ketua Dewan Direksi dan Komisaris perusahaan?")
print_response(result)

print("\n>>> TEST 3: Pertanyaan tentang modal")
result = query("Berapa modal dasar perusahaan dan bagaimana pembagiannya?")
print_response(result)

print("\n>>> TEST 4: Pertanyaan dalam bahasa Inggris")
result = query("What is the arbitration clause in this deed?")
print_response(result)

print("\n>>> TEST 5: Pertanyaan di luar konteks dokumen")
result = query("Berapa tarif pajak penghasilan badan di Indonesia tahun 2024?")
print_response(result)