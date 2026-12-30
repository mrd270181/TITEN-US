"""Kripto (Bitcoin) khusus untuk menu REKOMENDASI: harga harian 7 hari seminggu, terpisah dari tabel saham.

Menulis data/emiten/BTC-USD.json (format sama dengan emiten saham, tanpa LK) dan data/kripto.json (baris ringkas).
Tidak ikut screener, HARGA, SCALPING, atau penentuan tanggal batas data saham.
"""
import os
from datetime import date, datetime, timedelta, timezone

import yfinance as yf

from ekspor import tulis_json

KRIPTO = [("BTC-USD", "Bitcoin")]
MULAI = "2024-10-21"          # sama dengan awal riwayat harga saham di TITEN US


def _bar(t):
    d = yf.download(t, start=MULAI, end=(date.today() + timedelta(days=1)).isoformat(),
                    auto_adjust=False, progress=False, threads=False)
    if d is None or d.empty:
        raise RuntimeError(f"{t} kosong")
    if hasattr(d.columns, "levels"):
        d.columns = d.columns.get_level_values(0)
    d = d.dropna(subset=["Close"])
    hari_ini = datetime.now(timezone.utc).date()            # bar hari berjalan (UTC) belum selesai -> buang
    d = d[[ix.date() < hari_ini for ix in d.index]]
    t_, o, h, l, c, v = [], [], [], [], [], []
    for ix, b in d.iterrows():
        cl = float(b["Close"])
        t_.append(ix.date().isoformat()); c.append(round(cl, 2))
        o.append(round(float(b["Open"]), 2)); h.append(round(float(b["High"]), 2)); l.append(round(float(b["Low"]), 2))
        v.append(int(float(b["Volume"]) / cl) if cl else 0)  # Yahoo: volume kripto dalam USD -> jumlah koin
    return {"t": t_, "o": o, "h": h, "l": l, "c": c, "v": v}


def _ringkas(t, nama, a):
    c, v, n = a["c"], a["v"], len(a["c"])
    pct = lambda x, y: None if not y else round(100 * (x / y - 1), 2)
    mundur = lambda k: c[-1 - k] if n > k else None
    akhir_th = [i for i, d in enumerate(a["t"]) if d < a["t"][-1][:4] + "-01-01"]
    rata = lambda xs: sum(xs) / len(xs) if xs else None
    vm5, vm20 = rata(v[-6:-1]), rata(v[-21:-1])
    hi, lo = max(a["h"][-365:]), min(a["l"][-365:])
    return {"ticker": t, "nama": nama, "sektor": "Kripto", "kripto": True, "sp500": False, "ndx": False, "dow": False,
            "tanggal": a["t"][-1], "open": a["o"][-1], "high": a["h"][-1], "low": a["l"][-1], "close": c[-1], "volume": v[-1],
            "nilai_transaksi": c[-1] * v[-1], "chg_1h": pct(c[-1], mundur(1)), "gap_open": pct(a["o"][-1], mundur(1)),
            "chg_1mg": pct(c[-1], mundur(7)), "chg_1bl": pct(c[-1], mundur(30)), "chg_3bl": pct(c[-1], mundur(91)),
            "chg_ytd": pct(c[-1], c[akhir_th[-1]]) if akhir_th else None, "chg_1th": pct(c[-1], mundur(365)),
            "vol_ma5": vm5, "vol_ma20": vm20, "vol_x_ma5": v[-1] / vm5 if vm5 else None, "vol_x_ma20": v[-1] / vm20 if vm20 else None,
            "ma20": rata(c[-20:]), "ma50": rata(c[-50:]), "ma200": rata(c[-200:]),
            "tinggi_52m": hi, "rendah_52m": lo, "dari_tinggi_52m": pct(c[-1], hi)}


def tulis(keluar):
    data_dir = os.path.join(keluar, "data")
    baris = []
    for t, nama in KRIPTO:
        a = _bar(t)
        tulis_json(os.path.join(data_dir, "emiten", f"{t}.json"),
                   {"harga": a, "lk": None, "cik": None, "akhir_fy": None, "rek": None, "kripto": True})
        baris.append(_ringkas(t, nama, a))
        print(f"kripto {t}: {len(a['t'])} hari ({a['t'][0]} s.d. {a['t'][-1]}), close {a['c'][-1]:,.0f}")
    tulis_json(os.path.join(data_dir, "kripto.json"),
               {"dibuat": datetime.now(timezone.utc).isoformat(timespec="seconds"), "baris": baris})
