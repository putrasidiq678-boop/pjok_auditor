# ============================================================
#  POJK AI-AUDITOR — Layer 4: Klasifikasi Kepatuhan
#  File: klasifikasi.py
#  Fungsi: menentukan status kepatuhan berdasarkan skor
#          similarity dari AI engine
# ============================================================

import pandas as pd

# ============================================================
# THRESHOLD KLASIFIKASI
# ============================================================
# Nilai ini bisa disesuaikan sesuai kebutuhan audit:
#   - Lebih ketat  → naikkan threshold PATUH
#   - Lebih longgar → turunkan threshold PATUH

THRESHOLD_PATUH    = 0.70   # skor >= 0.70 → Patuh
THRESHOLD_BERISIKO = 0.50   # skor >= 0.50 → Berisiko (antara 0.50-0.70)
                             # skor <  0.50 → Tidak Patuh


# ============================================================
# FUNGSI 1: TENTUKAN STATUS SATU KLAUSUL
# ============================================================

def tentukan_status(skor):
    """
    Menentukan status kepatuhan berdasarkan skor similarity.

    Parameter:
        skor (float): skor cosine similarity antara 0.0 - 1.0

    Return:
        str: 'Patuh', 'Berisiko', atau 'Tidak Patuh'
    """
    if skor >= THRESHOLD_PATUH:
        return "Patuh"
    elif skor >= THRESHOLD_BERISIKO:
        return "Berisiko"
    else:
        return "Tidak Patuh"


def warna_status(status):
    """Mengembalikan kode warna untuk setiap status (untuk laporan)."""
    return {
        "Patuh":       "#C8E6C9",   # hijau muda
        "Berisiko":    "#FFF9C4",   # kuning muda
        "Tidak Patuh": "#FFCDD2",   # merah muda
    }.get(status, "#FFFFFF")


def emoji_status(status):
    """Mengembalikan emoji untuk setiap status."""
    return {
        "Patuh":       "✅",
        "Berisiko":    "⚠️",
        "Tidak Patuh": "❌",
    }.get(status, "❓")


# ============================================================
# FUNGSI 2: KLASIFIKASI SEMUA HASIL
# ============================================================

def klasifikasi_semua(hasil_cocok):
    """
    Menambahkan kolom status kepatuhan ke semua hasil pencocokan.

    Parameter:
        hasil_cocok (list): output dari ai_engine.cocokkan_sop_vs_pojk()

    Return:
        list: hasil yang sama + tambahan kolom 'status' dan 'rekomendasi'
    """
    for item in hasil_cocok:
        skor   = item['skor_similarity']
        status = tentukan_status(skor)

        item['status']       = status
        item['warna']        = warna_status(status)
        item['emoji']        = emoji_status(status)
        item['rekomendasi']  = buat_rekomendasi(status, item)

    return hasil_cocok


# ============================================================
# FUNGSI 3: BUAT REKOMENDASI OTOMATIS
# ============================================================

def buat_rekomendasi(status, item):
    """
    Membuat teks rekomendasi otomatis berdasarkan status kepatuhan.

    Parameter:
        status (str) : 'Patuh', 'Berisiko', atau 'Tidak Patuh'
        item   (dict): data klausul yang dianalisis

    Return:
        str: teks rekomendasi untuk auditor
    """
    pasal  = item.get('pasal_terbaik', 'pasal terkait')
    skor   = item.get('skor_similarity', 0)

    if status == "Patuh":
        return (
            f"Klausul ini telah sesuai dengan {pasal} "
            f"(skor kemiripan: {skor:.0%}). "
            f"Tidak diperlukan tindakan korektif."
        )
    elif status == "Berisiko":
        return (
            f"Klausul ini memiliki kemiripan parsial dengan {pasal} "
            f"(skor: {skor:.0%}). "
            f"Disarankan untuk melakukan review dan penyelarasan "
            f"dengan ketentuan POJK yang berlaku."
        )
    else:
        return (
            f"Klausul ini tidak memiliki kesesuaian yang memadai "
            f"dengan {pasal} (skor: {skor:.0%}). "
            f"Diperlukan revisi menyeluruh agar sesuai dengan "
            f"ketentuan POJK yang berlaku."
        )


# ============================================================
# FUNGSI 4: KONVERSI KE DATAFRAME PANDAS
# ============================================================

def ke_dataframe(hasil_klasifikasi):
    """
    Mengubah hasil klasifikasi menjadi DataFrame pandas
    agar mudah ditampilkan di dashboard dan diekspor.

    Parameter:
        hasil_klasifikasi (list): output dari klasifikasi_semua()

    Return:
        pd.DataFrame: tabel hasil audit lengkap
    """
    baris = []
    for item in hasil_klasifikasi:
        baris.append({
            'Klausul SOP':        item['klausul'],
            'Isi Klausul':        item['isi_sop'][:200] + '...'
                                  if len(item['isi_sop']) > 200
                                  else item['isi_sop'],
            'Pasal POJK':         item['pasal_terbaik'],
            'Isi Pasal POJK':     item['isi_pojk'][:200] + '...'
                                  if len(item['isi_pojk']) > 200
                                  else item['isi_pojk'],
            'Skor Similarity':    item['skor_similarity'],
            'Status':             f"{item['emoji']} {item['status']}",
            'Rekomendasi':        item['rekomendasi'],
        })

    return pd.DataFrame(baris)


# ============================================================
# FUNGSI 5: RINGKASAN EKSEKUTIF
# ============================================================

def ringkasan_eksekutif(hasil_klasifikasi):
    """
    Menghitung statistik ringkasan untuk ditampilkan
    di bagian atas dashboard.

    Return:
        dict: statistik jumlah dan persentase per status
    """
    total      = len(hasil_klasifikasi)
    patuh      = sum(1 for h in hasil_klasifikasi if h['status'] == 'Patuh')
    berisiko   = sum(1 for h in hasil_klasifikasi if h['status'] == 'Berisiko')
    tidak      = sum(1 for h in hasil_klasifikasi if h['status'] == 'Tidak Patuh')
    skor_rata  = sum(h['skor_similarity'] for h in hasil_klasifikasi) / total if total else 0

    return {
        'total':           total,
        'patuh':           patuh,
        'berisiko':        berisiko,
        'tidak_patuh':     tidak,
        'pct_patuh':       round(patuh / total * 100, 1) if total else 0,
        'pct_berisiko':    round(berisiko / total * 100, 1) if total else 0,
        'pct_tidak':       round(tidak / total * 100, 1) if total else 0,
        'skor_rata_rata':  round(skor_rata, 4),
        'tingkat_risiko':  "Tinggi" if tidak / total > 0.3 else
                           "Sedang" if berisiko / total > 0.3 else "Rendah"
                           if total else "N/A"
    }


# ============================================================
# TEST MANDIRI — jalankan: python klasifikasi.py
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("  TEST KLASIFIKASI KEPATUHAN")
    print("=" * 50)

    # Data dummy untuk test
    hasil_dummy = [
        {'klausul': 'Klausul 1', 'isi_sop': 'Analisis debitur wajib dilakukan.',
         'pasal_terbaik': 'Pasal 1', 'isi_pojk': 'Bank wajib menganalisis debitur.',
         'skor_similarity': 0.82, 'top3_referensi': []},
        {'klausul': 'Klausul 2', 'isi_sop': 'Pencairan dilakukan setelah persetujuan.',
         'pasal_terbaik': 'Pasal 2', 'isi_pojk': 'Pencairan kredit hanya setelah dokumen lengkap.',
         'skor_similarity': 0.61, 'top3_referensi': []},
        {'klausul': 'Klausul 3', 'isi_sop': 'Nasabah mengisi formulir pendaftaran.',
         'pasal_terbaik': 'Pasal 3', 'isi_pojk': 'Bank wajib mengelola risiko kredit.',
         'skor_similarity': 0.32, 'top3_referensi': []},
    ]

    hasil = klasifikasi_semua(hasil_dummy)
    df    = ke_dataframe(hasil)
    stats = ringkasan_eksekutif(hasil)

    print("\n--- Hasil Klasifikasi ---")
    for h in hasil:
        print(f"{h['emoji']} {h['klausul']:12} | Skor: {h['skor_similarity']} | {h['status']}")

    print("\n--- Ringkasan ---")
    for k, v in stats.items():
        print(f"  {k:20}: {v}")