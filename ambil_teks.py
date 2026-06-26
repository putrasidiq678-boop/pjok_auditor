# ============================================================
#  POJK AI-AUDITOR — Layer 1 & 2: Ekstraksi Teks PDF
#  File: ambil_teks.py
#  Fungsi: membaca PDF SOP bank & PDF POJK, lalu memecah
#          teks menjadi potongan (chunks) siap dianalisis AI
# ============================================================

import pdfplumber   # library untuk membaca PDF
import re           # untuk memproses teks dengan regex
import os           # untuk cek file

# ============================================================
# FUNGSI 1: BACA PDF DAN EKSTRAK SEMUA TEKS
# ============================================================

def ekstrak_teks_pdf(path_file):
    """
    Membaca file PDF dan mengekstrak semua teksnya.

    Parameter:
        path_file (str): lokasi file PDF di komputer

    Return:
        str: semua teks dari PDF digabung jadi satu string
    """
    if not os.path.exists(path_file):
        print(f"  File tidak ditemukan: {path_file}")
        return ""

    semua_teks = []

    with pdfplumber.open(path_file) as pdf:
        total_halaman = len(pdf.pages)
        print(f"  Total halaman: {total_halaman}")

        for i, halaman in enumerate(pdf.pages, 1):
            teks = halaman.extract_text()
            if teks:
                semua_teks.append(teks)

    return "\n".join(semua_teks)


# ============================================================
# FUNGSI 2: BERSIHKAN TEKS
# ============================================================

def bersihkan_teks(teks):
    """
    Membersihkan teks hasil ekstraksi PDF:
    - Hapus baris kosong berlebih
    - Hapus karakter aneh
    - Rapikan spasi

    Parameter:
        teks (str): teks mentah dari PDF

    Return:
        str: teks yang sudah bersih
    """
    # Hapus karakter non-printable kecuali newline
    teks = re.sub(r'[^\x20-\x7E\n\t\u00C0-\u024F\u1E00-\u1EFF]', ' ', teks)

    # Hapus spasi berlebih
    teks = re.sub(r'[ \t]+', ' ', teks)

    # Maksimal 2 baris kosong berturut-turut
    teks = re.sub(r'\n{3,}', '\n\n', teks)

    return teks.strip()


# ============================================================
# FUNGSI 3: PECAH TEKS POJK PER PASAL
# ============================================================

def pecah_per_pasal(teks_pojk):
    """
    Memecah teks POJK menjadi potongan per pasal.
    POJK biasanya punya format: "Pasal 1", "Pasal 2", dst.

    Jika format pasal tidak ditemukan, teks dipecah
    per paragraf sebagai fallback.

    Parameter:
        teks_pojk (str): teks lengkap dari PDF POJK

    Return:
        list: daftar dict berisi nomor pasal dan isinya
              contoh: [{'pasal': 'Pasal 1', 'isi': '...'}]
    """
    # Coba pecah berdasarkan "Pasal X"
    pola_pasal = re.compile(
        r'(Pasal\s+\d+[A-Z]?)',
        re.IGNORECASE
    )

    bagian = pola_pasal.split(teks_pojk)

    hasil = []

    if len(bagian) > 1:
        # Format pasal ditemukan
        i = 1
        while i < len(bagian) - 1:
            judul_pasal = bagian[i].strip()
            isi_pasal   = bagian[i + 1].strip() if i + 1 < len(bagian) else ""

            if isi_pasal:
                hasil.append({
                    'pasal': judul_pasal,
                    'isi':   isi_pasal,
                    'teks_lengkap': f"{judul_pasal}\n{isi_pasal}"
                })
            i += 2
    else:
        # Fallback: pecah per paragraf (min 50 karakter)
        paragraf = [p.strip() for p in teks_pojk.split('\n\n') if len(p.strip()) > 50]
        for idx, p in enumerate(paragraf, 1):
            hasil.append({
                'pasal': f"Paragraf {idx}",
                'isi':   p,
                'teks_lengkap': p
            })

    return hasil


# ============================================================
# FUNGSI 4: PECAH TEKS SOP PER KLAUSUL
# ============================================================

def pecah_per_klausul(teks_sop):
    """
    Memecah teks SOP bank menjadi potongan per klausul/bagian.
    SOP biasanya punya format bernomor: "1.", "1.1", "A.", dst.

    Parameter:
        teks_sop (str): teks lengkap dari PDF SOP

    Return:
        list: daftar dict berisi nomor klausul dan isinya
    """
    # Pola nomor klausul: "1.", "1.1", "1.1.1", "A.", "I."
    pola_klausul = re.compile(
        r'\n(\d+\.[\d\.]*\s+[A-Z]|[A-Z]\.\s+[A-Z]|[IVX]+\.\s+[A-Z])',
    )

    # Coba split berdasarkan pola klausul
    bagian = pola_klausul.split(teks_sop)

    hasil = []

    if len(bagian) > 2:
        # Format klausul ditemukan
        for i in range(1, len(bagian) - 1, 2):
            judul = bagian[i].strip()
            isi   = bagian[i + 1].strip() if i + 1 < len(bagian) else ""
            if isi and len(isi) > 30:
                hasil.append({
                    'klausul': judul,
                    'isi':     isi,
                    'teks_lengkap': f"{judul} {isi}"
                })
    else:
        # Fallback: pecah per paragraf
        paragraf = [p.strip() for p in teks_sop.split('\n\n') if len(p.strip()) > 50]
        for idx, p in enumerate(paragraf, 1):
            hasil.append({
                'klausul': f"Klausul {idx}",
                'isi':     p,
                'teks_lengkap': p
            })

    return hasil


# ============================================================
# FUNGSI 5: PROSES LENGKAP (dipanggil dari dashboard)
# ============================================================

def proses_pdf(path_sop, path_pojk):
    """
    Fungsi utama yang menggabungkan semua langkah:
    1. Baca kedua PDF
    2. Bersihkan teks
    3. Pecah menjadi chunks

    Parameter:
        path_sop  (str): path ke file PDF SOP bank
        path_pojk (str): path ke file PDF POJK

    Return:
        tuple: (list klausul SOP, list pasal POJK)
    """
    print("📄 Membaca PDF SOP bank...")
    teks_sop  = ekstrak_teks_pdf(path_sop)
    teks_sop  = bersihkan_teks(teks_sop)

    print("📄 Membaca PDF POJK...")
    teks_pojk = ekstrak_teks_pdf(path_pojk)
    teks_pojk = bersihkan_teks(teks_pojk)

    print("✂️  Memecah teks SOP per klausul...")
    klausul_sop  = pecah_per_klausul(teks_sop)

    print("✂️  Memecah teks POJK per pasal...")
    pasal_pojk   = pecah_per_pasal(teks_pojk)

    print(f"\n✅ Hasil ekstraksi:")
    print(f"   SOP  : {len(klausul_sop)} klausul ditemukan")
    print(f"   POJK : {len(pasal_pojk)} pasal ditemukan")

    return klausul_sop, pasal_pojk


# ============================================================
# TEST MANDIRI — jalankan: python ambil_teks.py
# ============================================================

if __name__ == "__main__":
    print("=" * 50)
    print("  TEST EKSTRAKSI PDF")
    print("=" * 50)

    # Ganti dengan path PDF kamu
    sop_path  = input("\nPath file PDF SOP bank : ").strip()
    pojk_path = input("Path file PDF POJK     : ").strip()

    klausul, pasal = proses_pdf(sop_path, pojk_path)

    print("\n--- Contoh 3 klausul SOP pertama ---")
    for k in klausul[:3]:
        print(f"\n[{k['klausul']}]")
        print(k['isi'][:200] + "...")

    print("\n--- Contoh 3 pasal POJK pertama ---")
    for p in pasal[:3]:
        print(f"\n[{p['pasal']}]")
        print(p['isi'][:200] + "...")