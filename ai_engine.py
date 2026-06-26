# ============================================================
#  POJK AI-AUDITOR — Layer 3: AI Matching Engine
#  File: ai_engine.py
#  Fungsi: membandingkan klausul SOP bank vs pasal POJK
#          menggunakan semantic similarity berbasis AI
#
#  Cara kerja:
#  1. Setiap teks diubah jadi "embedding" (vektor angka)
#     oleh model AI (sentence-transformers)
#  2. Dua vektor dibandingkan dengan cosine similarity
#  3. Skor 0.0 - 1.0: makin tinggi = makin mirip maknanya
# ============================================================

from sentence_transformers import SentenceTransformer, util
import numpy as np
import torch
import os

# ============================================================
# KONFIGURASI MODEL AI
# ============================================================

# Model yang digunakan:
# - 'paraphrase-multilingual-MiniLM-L12-v2' → support Bahasa Indonesia!
# - Ukuran kecil (~120MB), akurat untuk teks hukum/regulasi
# - Download otomatis saat pertama kali dijalankan

NAMA_MODEL = "paraphrase-multilingual-MiniLM-L12-v2"


# ============================================================
# FUNGSI 1: LOAD MODEL AI
# ============================================================

def load_model():
    """
    Memuat model AI sentence transformer.
    Model akan didownload otomatis (~120MB) jika belum ada.

    Return:
        SentenceTransformer: model yang siap digunakan
    """
    print(f"🤖 Memuat model AI: {NAMA_MODEL}")
    print("   (Download otomatis ~120MB jika belum ada, tunggu sebentar...)")

    model = SentenceTransformer(NAMA_MODEL)
    print("   ✅ Model berhasil dimuat!")
    return model


# ============================================================
# FUNGSI 2: BUAT EMBEDDING (ubah teks → vektor angka)
# ============================================================

def buat_embedding(model, daftar_teks):
    """
    Mengubah daftar teks menjadi embedding (representasi vektor).
    Embedding inilah yang memungkinkan AI 'memahami' makna teks.

    Parameter:
        model       : model AI yang sudah diload
        daftar_teks : list berisi string teks

    Return:
        tensor: matriks embedding (satu baris per teks)
    """
    embeddings = model.encode(
        daftar_teks,
        convert_to_tensor=True,
        show_progress_bar=True,
        batch_size=32
    )
    return embeddings


# ============================================================
# FUNGSI 3: HITUNG COSINE SIMILARITY
# ============================================================

def hitung_similarity(embedding_a, embedding_b):
    """
    Menghitung kemiripan makna antara dua embedding.
    Menggunakan cosine similarity:
      - Skor 1.0 = identik
      - Skor 0.7+ = sangat mirip
      - Skor 0.5  = agak mirip
      - Skor 0.0  = tidak ada kemiripan

    Parameter:
        embedding_a : vektor teks pertama
        embedding_b : vektor teks kedua

    Return:
        float: skor kemiripan antara 0.0 - 1.0
    """
    skor = util.cos_sim(embedding_a, embedding_b)
    return float(skor[0][0])


# ============================================================
# FUNGSI 4: COCOKKAN SETIAP KLAUSUL SOP vs SEMUA PASAL POJK
# ============================================================

def cocokkan_sop_vs_pojk(model, klausul_sop, pasal_pojk):
    """
    Fungsi utama: membandingkan setiap klausul SOP
    dengan semua pasal POJK, lalu menemukan pasal mana
    yang paling relevan untuk setiap klausul.

    Parameter:
        model       : model AI sentence transformer
        klausul_sop : list dict dari ambil_teks.pecah_per_klausul()
        pasal_pojk  : list dict dari ambil_teks.pecah_per_pasal()

    Return:
        list: hasil pencocokan berisi skor similarity tertinggi
              untuk setiap klausul SOP
    """
    print("\n🔄 Membuat embedding untuk semua teks...")

    # Ambil teks dari setiap klausul dan pasal
    teks_sop  = [k['teks_lengkap'] for k in klausul_sop]
    teks_pojk = [p['teks_lengkap'] for p in pasal_pojk]

    # Buat embedding untuk semua teks sekaligus (lebih efisien)
    print("   Embedding SOP bank...")
    emb_sop  = buat_embedding(model, teks_sop)

    print("   Embedding pasal POJK...")
    emb_pojk = buat_embedding(model, teks_pojk)

    # Hitung similarity matrix (semua klausul vs semua pasal)
    print("\n🔍 Menghitung cosine similarity...")
    matriks_similarity = util.cos_sim(emb_sop, emb_pojk)

    # Untuk setiap klausul SOP, temukan pasal POJK paling relevan
    hasil = []

    for i, klausul in enumerate(klausul_sop):
        # Ambil skor similarity klausul ini vs semua pasal POJK
        skor_semua = matriks_similarity[i].numpy()

        # Temukan indeks pasal dengan skor tertinggi
        idx_terbaik  = int(np.argmax(skor_semua))
        skor_terbaik = float(skor_semua[idx_terbaik])

        # Ambil 3 pasal paling relevan (untuk referensi)
        top3_idx   = np.argsort(skor_semua)[::-1][:3]
        top3_pasal = [
            {
                'pasal': pasal_pojk[j]['pasal'],
                'skor':  round(float(skor_semua[j]), 4),
                'isi':   pasal_pojk[j]['isi'][:150] + '...'
                         if len(pasal_pojk[j]['isi']) > 150
                         else pasal_pojk[j]['isi']
            }
            for j in top3_idx
        ]

        hasil.append({
            'klausul':         klausul['klausul'],
            'isi_sop':         klausul['isi'],
            'pasal_terbaik':   pasal_pojk[idx_terbaik]['pasal'],
            'isi_pojk':        pasal_pojk[idx_terbaik]['isi'],
            'skor_similarity': round(skor_terbaik, 4),
            'top3_referensi':  top3_pasal
        })

    print(f"✅ Selesai! {len(hasil)} klausul berhasil dianalisis.")
    return hasil


# ============================================================
# FUNGSI 5: RINGKASAN STATISTIK HASIL
# ============================================================

def ringkasan_hasil(hasil_cocok):
    """
    Menghitung ringkasan statistik dari hasil pencocokan.

    Parameter:
        hasil_cocok: list hasil dari cocokkan_sop_vs_pojk()

    Return:
        dict: statistik ringkasan
    """
    from klasifikasi import tentukan_status   # import dari layer 4

    skor_semua = [h['skor_similarity'] for h in hasil_cocok]
    status_semua = [tentukan_status(s) for s in skor_semua]

    return {
        'total_klausul':  len(hasil_cocok),
        'patuh':          status_semua.count('Patuh'),
        'berisiko':       status_semua.count('Berisiko'),
        'tidak_patuh':    status_semua.count('Tidak Patuh'),
        'skor_rata_rata': round(float(np.mean(skor_semua)), 4),
        'skor_tertinggi': round(float(np.max(skor_semua)), 4),
        'skor_terendah':  round(float(np.min(skor_semua)), 4),
    }


# ============================================================
# TEST MANDIRI — jalankan: python ai_engine.py
# ============================================================

if __name__ == "__main__":
    print("=" * 55)
    print("  TEST AI ENGINE — SEMANTIC SIMILARITY")
    print("=" * 55)

    # Data dummy untuk test
    klausul_dummy = [
        {
            'klausul': 'Klausul 1',
            'isi': 'Bank wajib melakukan analisis kelayakan calon debitur sebelum memberikan kredit.',
            'teks_lengkap': 'Klausul 1: Bank wajib melakukan analisis kelayakan calon debitur sebelum memberikan kredit.'
        },
        {
            'klausul': 'Klausul 2',
            'isi': 'Prosedur pencairan dana dilakukan setelah dokumen lengkap dan disetujui komite.',
            'teks_lengkap': 'Klausul 2: Prosedur pencairan dana dilakukan setelah dokumen lengkap dan disetujui komite.'
        },
    ]

    pasal_dummy = [
        {
            'pasal': 'Pasal 1',
            'isi': 'Bank wajib memiliki kebijakan dan prosedur perkreditan yang memadai termasuk analisis debitur.',
            'teks_lengkap': 'Pasal 1: Bank wajib memiliki kebijakan dan prosedur perkreditan yang memadai termasuk analisis debitur.'
        },
        {
            'pasal': 'Pasal 2',
            'isi': 'Pencairan kredit hanya dapat dilakukan setelah seluruh persyaratan administrasi terpenuhi.',
            'teks_lengkap': 'Pasal 2: Pencairan kredit hanya dapat dilakukan setelah seluruh persyaratan administrasi terpenuhi.'
        },
        {
            'pasal': 'Pasal 3',
            'isi': 'Bank wajib memiliki sistem pengendalian internal yang memadai.',
            'teks_lengkap': 'Pasal 3: Bank wajib memiliki sistem pengendalian internal yang memadai.'
        },
    ]

    # Load model dan jalankan pencocokan
    model  = load_model()
    hasil  = cocokkan_sop_vs_pojk(model, klausul_dummy, pasal_dummy)

    print("\n--- Hasil Pencocokan ---")
    for h in hasil:
        print(f"\nKlausul : {h['klausul']}")
        print(f"Pasal   : {h['pasal_terbaik']}")
        print(f"Skor    : {h['skor_similarity']}")
        print(f"Isi SOP : {h['isi_sop'][:80]}...")