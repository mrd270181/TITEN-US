# diagnosa_sec.py - cek kenapa LK beberapa emiten berhenti di kuartal lama (dijalankan manual lewat Actions)
import json, os, sys, time, urllib.request, gzip
UA = os.environ.get("SEC_USER_AGENT") or "TITEN-US nama@email.com"
def ambil(url):
    r = urllib.request.Request(url, headers={"User-Agent": UA, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(r, timeout=60) as f:
        b = f.read()
        if f.headers.get("Content-Encoding") == "gzip": b = gzip.decompress(b)
    return json.loads(b)
for t, cik in [("NEE", 753308), ("C", 831001), ("PLD", 1045609), ("SO", 92122), ("AAPL", 320193)]:
    s = ambil(f"https://data.sec.gov/submissions/CIK{cik:010d}.json")
    rc = s["filings"]["recent"]
    q = [(rc["form"][i], rc["filingDate"][i], rc["reportDate"][i], rc["isXBRL"][i], rc["primaryDocument"][i]) for i in range(len(rc["form"])) if rc["form"][i] in ("10-Q", "10-K")][:4]
    print(t, "pengajuan terakhir:", q)
    time.sleep(0.2)
    f = ambil(f"https://data.sec.gov/api/xbrl/companyfacts/CIK{cik:010d}.json")
    terbaru = {}
    for taks, tags in f["facts"].items():
        for tag, isi in tags.items():
            for sat, d in isi["units"].items():
                for x in d:
                    if x.get("filed", "") > terbaru.get("filed", ""): terbaru = {"filed": x["filed"], "form": x.get("form"), "tag": tag, "end": x["end"]}
    rev = [(tag, max(x["end"] for x in isi["units"].get("USD", [{"end": ""}]))) for tag, isi in f["facts"].get("us-gaap", {}).items() if "Revenue" in tag]
    print("   companyfacts fakta terbaru:", terbaru)
    print("   tag pendapatan & periode terakhirnya:", sorted(rev, key=lambda x: x[1], reverse=True)[:5])
    time.sleep(0.2)
