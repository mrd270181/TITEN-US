# diagnosa_sec.py - uji jalur cadangan sec.lengkapi_dari_laporan (dijalankan manual lewat Actions)
import sys, os, time, collections
sys.path.insert(0, os.path.dirname(__file__))
import sec
for t, cik in [("NEE", 753308), ("C", 831001), ("PLD", 1045609), ("SO", 92122), ("AAPL", 320193), ("MSFT", 789019)]:
    t0 = time.time()
    baris, fakta = sec.tarik_satu(t, cik)
    per = collections.defaultdict(set)
    for b in baris:
        per[b[1]].add((b[3], b[2], str(b[5]), b[6]))   # pos -> (periode, tahun_buku, akhir, nilai)
    def akhir(pos): return sorted(per[pos], key=lambda x: x[2])[-3:] if per[pos] else None
    print(t, f"{time.time()-t0:.1f}s", "baris", len(baris))
    for pos in ("pendapatan", "laba_bersih", "total_aset", "arus_kas_operasi"):
        print("   ", pos, akhir(pos))
    time.sleep(0.3)
