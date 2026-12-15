# premarket.py - harga & volume PRE-MARKET semua emiten (untuk HARGA > SCALPING), dijalankan malam WIB
# sebelum bursa New York buka. Menulis <situs>/data/premarket.json:
#   {"sesi": "YYYY-MM-DD" (tanggal New York sesi hari itu), "waktu": "HH.MM" (WIB),
#    "d": {TICKER: [harga_pm_terakhir, gap_pm_persen, volume_pm]}}
import json, logging, os, sys, time
from datetime import datetime
from zoneinfo import ZoneInfo
import pandas as pd
import yfinance as yf

logging.getLogger("yfinance").setLevel(logging.CRITICAL)
NY, WIB = ZoneInfo("America/New_York"), ZoneInfo("Asia/Jakarta")
UKURAN = 100


def main(situs):
    data = os.path.join(situs, "data")
    ohlc = json.load(open(os.path.join(data, "harga-ohlc.json"), encoding="utf-8"))
    kini = datetime.now(NY)
    hari_ini = kini.date()
    if not (4 * 60 <= kini.hour * 60 + kini.minute < 9 * 60 + 30) or kini.weekday() >= 5:
        print(f"New York {kini:%a %H:%M} - di luar jam pre-market (04.00–09.30), dilewati"); return
    if ohlc["t"][-1] >= hari_ini.isoformat():
        print(f"data harian sudah sampai {ohlc['t'][-1]} - bukan waktu pre-market, dilewati"); return
    close = {t: next((x for x in reversed(d[3]) if x is not None), None) for t, d in ohlc["d"].items()}
    tickers = [t for t, c in close.items() if c]
    hasil = {}
    for i in range(0, len(tickers), UKURAN):
        kel = tickers[i:i + UKURAN]
        try:
            df = yf.download(kel, period="5d", interval="5m", prepost=True, group_by="ticker",
                             threads=True, progress=False, auto_adjust=False)
        except Exception as e:
            print(f"   kelompok {i // UKURAN + 1} gagal ({e})"); continue
        for t in kel:
            try:
                sub = df[t] if isinstance(df.columns, pd.MultiIndex) else df
                sub = sub.dropna(subset=["Close"])
                if sub.empty:
                    continue
                idx = sub.index.tz_convert(NY) if sub.index.tz is not None else sub.index.tz_localize("UTC").tz_convert(NY)
                pm = sub[(idx.date == hari_ini) & ((idx.hour * 60 + idx.minute) < 9 * 60 + 30)]
                if pm.empty:
                    continue
                harga = float(pm["Close"].iloc[-1])
                vol = int(pm["Volume"].fillna(0).sum())
                hasil[t] = [round(harga, 4 if harga < 1 else 2), round(100 * (harga / close[t] - 1), 2), vol]
            except Exception:
                continue
        time.sleep(1)
    if len(hasil) < 50:
        print(f"hanya {len(hasil)} emiten punya data pre-market hari ini (libur / terlalu pagi?) - tidak ditulis"); return
    keluar = {"sesi": hari_ini.isoformat(), "waktu": datetime.now(WIB).strftime("%H.%M"), "d": hasil}
    with open(os.path.join(data, "premarket.json"), "w", encoding="utf-8") as f:
        json.dump(keluar, f, separators=(",", ":"))
    besar = sorted(hasil.items(), key=lambda x: -abs(x[1][1]))[:5]
    print(f"pre-market {hari_ini}: {len(hasil)} emiten, jam {keluar['waktu']} WIB; gap terbesar: " +
          ", ".join(f"{t} {v[1]:+.1f}%" for t, v in besar))


if __name__ == "__main__":
    main(sys.argv[1] if len(sys.argv) > 1 else "situs")
