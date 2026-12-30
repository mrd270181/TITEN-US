"""Kripto (Bitcoin) di TITEN US.

- data/emiten/BTC-USD.json: harga harian 7 hari seminggu sejak 21 Okt 2024 (REKOMENDASI dan chart CARI), tanpa LK.
- ringkasan.json, harga-semua.json, harga-ohlc.json: BTC ditambahkan sebagai satu baris (sektor "Kripto") pada
  tanggal bursa saham saja, supaya ikut SCREENER, ANALISA, dan HARGA sejajar dengan saham.
Dijalankan SETELAH ekspor saham, jadi tidak memengaruhi tanggal batas data saham.
"""
import os
from datetime import date, datetime, timedelta, timezone

import yfinance as yf

import json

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
    # bar terakhir bisa hari berjalan (UTC): dipertahankan supaya harga paling baru ikut terlihat;
    # pembaruan pagi WIB (±22.30-02.30 UTC) jatuh setelah bursa New York tutup, jadi sejajar dengan close saham.
    hari = {}
    for ix, b in d.iterrows():
        hari[ix.date().isoformat()] = (float(b["Open"]), float(b["High"]), float(b["Low"]), float(b["Close"]), float(b["Volume"] or 0))
    # Yahoo kadang melewatkan 1-2 hari terakhir pada data harian kripto (30 Des 2026: 29 Des hilang).
    # Bangun ulang 7 hari terakhir dari data per jam (hari = 00.00-24.00 UTC) dan isi/ganti.
    try:
        j = yf.download(t, period="8d", interval="1h", auto_adjust=False, progress=False, threads=False)
        if hasattr(j.columns, "levels"):
            j.columns = j.columns.get_level_values(0)
        j = j.dropna(subset=["Close"])
        if j.index.tz is not None:
            j.index = j.index.tz_convert("UTC")
        kel = {}
        for ix, b in j.iterrows():
            kel.setdefault(ix.date().isoformat(), []).append(b)
        for tg, bs in sorted(kel.items())[1:]:          # hari pertama bisa terpotong -> lewati
            hari[tg] = (float(bs[0]["Open"]), max(float(x["High"]) for x in bs), min(float(x["Low"]) for x in bs),
                        float(bs[-1]["Close"]), sum(float(x["Volume"] or 0) for x in bs))
    except Exception as e:
        print(f"   kripto {t}: data per jam gagal ({e}) - pakai data harian saja")
    t_, o, h, l, c, v = [], [], [], [], [], []
    for tg in sorted(hari):
        op, hi, lo, cl, vo = hari[tg]
        t_.append(tg); c.append(round(cl, 2)); o.append(round(op, 2)); h.append(round(hi, 2)); l.append(round(lo, 2))
        v.append(int(vo / cl) if cl else 0)                  # Yahoo: volume kripto dalam USD -> jumlah koin
    return {"t": t_, "o": o, "h": h, "l": l, "c": c, "v": v}


def _ringkas(t, nama, a):
    c, v, n = a["c"], a["v"], len(a["c"])
    pct = lambda x, y: None if not y else round(100 * (x / y - 1), 2)
    mundur = lambda k: c[-1 - k] if n > k else None
    akhir_th = [i for i, d in enumerate(a["t"]) if d < a["t"][-1][:4] + "-01-01"]
    rata = lambda xs: sum(xs) / len(xs) if xs else None
    vm5, vm20 = rata(v[-6:-1]), rata(v[-21:-1])
    hi, lo = max(a["h"][-365:]), min(a["l"][-365:])
    return {"ticker": t, "nama": nama, "sektor": "Kripto", "sp500": False, "ndx": False, "dow": False,
            "tanggal": a["t"][-1], "open": a["o"][-1], "high": a["h"][-1], "low": a["l"][-1], "close": c[-1], "volume": v[-1],
            "nilai_transaksi": c[-1] * v[-1], "chg_1h": pct(c[-1], mundur(1)), "gap_open": pct(a["o"][-1], mundur(1)),
            "chg_1mg": pct(c[-1], mundur(7)), "chg_1bl": pct(c[-1], mundur(30)), "chg_3bl": pct(c[-1], mundur(91)),
            "chg_ytd": pct(c[-1], c[akhir_th[-1]]) if akhir_th else None, "chg_1th": pct(c[-1], mundur(365)),
            "vol_ma5": vm5, "vol_ma20": vm20, "vol_x_ma5": v[-1] / vm5 if vm5 else None, "vol_x_ma20": v[-1] / vm20 if vm20 else None,
            "ma20": rata(c[-20:]), "ma50": rata(c[-50:]), "ma200": rata(c[-200:]),
            "tinggi_52m": hi, "rendah_52m": lo, "dari_tinggi_52m": pct(c[-1], hi)}


def _baca(jalur):
    with open(jalur, encoding="utf-8") as fh:
        return json.load(fh)


def _gabung(data_dir, t, a, baris):
    """Sisipkan BTC ke berkas gabungan saham, pada tanggal bursa saham; perbarui sidik di manifest."""
    sidik = {}
    pos = {d: i for i, d in enumerate(a["t"])}
    rk = _baca(os.path.join(data_dir, "ringkasan.json"))
    rk["baris"] = [b for b in rk["baris"] if b[0] != t] + [[baris.get(k) for k in rk["kolom"]]]
    sidik["ringkasan.json"] = tulis_json(os.path.join(data_dir, "ringkasan.json"), rk)
    hs = _baca(os.path.join(data_dir, "harga-semua.json"))
    hs["d"][t] = [[a["c"][pos[d]] if d in pos else None for d in hs["t"]],
                  [round(a["v"][pos[d]] / 1000) if d in pos else None for d in hs["t"]]]
    sidik["harga-semua.json"] = tulis_json(os.path.join(data_dir, "harga-semua.json"), hs)
    ho = _baca(os.path.join(data_dir, "harga-ohlc.json"))
    ho["d"][t] = [[a[k][pos[d]] if d in pos else None for d in ho["t"]] for k in ("o", "h", "l", "c", "v")]
    sidik["harga-ohlc.json"] = tulis_json(os.path.join(data_dir, "harga-ohlc.json"), ho)
    m = _baca(os.path.join(data_dir, "manifest.json"))
    m["sidik"] = {**m.get("sidik", {}), **sidik}
    tulis_json(os.path.join(data_dir, "manifest.json"), m)


def tulis(keluar):
    data_dir = os.path.join(keluar, "data")
    for t, nama in KRIPTO:
        a = _bar(t)
        tulis_json(os.path.join(data_dir, "emiten", f"{t}.json"),
                   {"harga": a, "lk": None, "cik": None, "akhir_fy": None, "rek": None, "kripto": True})
        _gabung(data_dir, t, a, _ringkas(t, nama, a))
        bolong = sum(1 for x, y in zip(a["t"], a["t"][1:]) if (date.fromisoformat(y) - date.fromisoformat(x)).days != 1)
        print(f"kripto {t}: {len(a['t'])} hari ({a['t'][0]} s.d. {a['t'][-1]}), close {a['c'][-1]:,.0f}, celah tanggal {bolong}")
