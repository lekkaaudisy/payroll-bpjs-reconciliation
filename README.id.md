# Rekonsiliasi Gaji dan BPJS

Mencocokkan daftar gaji dengan daftar peserta BPJS Ketenagakerjaan dan BPJS Kesehatan, lalu menunjukkan siapa yang belum terdaftar, siapa yang salah tagih, dan siapa yang potongannya keliru.

*[English version](README.md)*

![Sheet temuan](docs/findings.png)

> Semua data di repo ini fiktif. Namanya kombinasi acak dari nama umum, dibuat oleh [`scripts/generate_data.py`](scripts/generate_data.py).

## Kenapa tidak cukup pakai VLOOKUP

Ketiga daftar tidak punya nomor karyawan yang sama, dan ejaan namanya beda-beda, misalnya `Muh. Rizky` dan `MUHAMMAD RIZKY`. Urutan pencocokannya:

1. Nama dan tanggal lahir sama, setelah gelar dibuang dan singkatan umum disamakan
2. Nama hampir sama dan tanggal lahir sama
3. Nama sama tapi tanggal lahir beda, hanya kalau orangnya cuma satu di kedua daftar

Nama yang mirip tanpa tanggal lahir yang cocok tidak pernah dicocokkan otomatis, cuma ditampilkan sebagai saran.

## Yang ditemukan

- Masih ditagih padahal sudah tidak ada di daftar gaji
- Ditagih dua kali
- Gaji dipotong tapi orangnya tidak terdaftar
- Potongan, upah lapor, atau tagihan yang tidak sesuai
- Ejaan nama atau tanggal lahir yang perlu dibetulkan

Tiap temuan ada nilai rupiahnya per bulan, diurutkan dari yang terbesar.

## Cara pakai

Butuh Python 3.11 ke atas.

```bash
pip install -e ".[dev]"
payroll-recon          # hasil: output/reconciliation.xlsx
pytest
```

Tarif dan batas upah ada di [`rates.toml`](rates.toml). Cek lagi ke BPJS sebelum dipakai beneran, karena batasnya berubah tiap tahun dan tarif JKK tergantung tingkat risiko usaha. JKP belum dihitung.
