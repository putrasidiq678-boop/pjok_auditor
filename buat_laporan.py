from fpdf import FPDF
from datetime import datetime

class LaporanAudit(FPDF):
    def __init__(self, nama_bank="", nama_pojk=""):
        super().__init__()
        self.nama_bank = nama_bank
        self.nama_pojk = nama_pojk
        self.set_auto_page_break(auto=True, margin=20)
        self.set_margins(20, 20, 20)

    def header(self):
        self.set_font('Helvetica', 'B', 9)
        self.set_text_color(100, 100, 100)
        self.cell(0, 8, 'POJK AI-AUDITOR - Laporan Audit Kepatuhan', align='L')
        self.set_font('Helvetica', '', 9)
        self.cell(0, 8, f'Halaman {self.page_no()}', align='R', new_x='LMARGIN', new_y='NEXT')
        self.set_draw_color(200, 200, 200)
        self.line(20, self.get_y(), 190, self.get_y())
        self.ln(4)

    def footer(self):
        self.set_y(-15)
        self.set_font('Helvetica', 'I', 8)
        self.set_text_color(150, 150, 150)
        tgl = datetime.now().strftime('%d %B %Y, %H:%M')
        self.cell(0, 10, f'Dokumen rahasia - Dibuat otomatis oleh POJK AI-Auditor pada {tgl}', align='C')

    def judul_seksi(self, teks):
        self.ln(4)
        self.set_font('Helvetica', 'B', 12)
        self.set_text_color(13, 71, 161)
        self.cell(0, 8, teks, new_x='LMARGIN', new_y='NEXT')
        self.set_draw_color(13, 71, 161)
        self.line(20, self.get_y(), 190, self.get_y())
        self.set_text_color(0, 0, 0)
        self.ln(3)

def buat_laporan_pdf(hasil_klasifikasi, ringkasan, nama_bank, nama_pojk, path_output="Laporan_Audit_POJK.pdf"):
    pdf = LaporanAudit(nama_bank=nama_bank, nama_pojk=nama_pojk)
    pdf.add_page()

    tgl = datetime.now().strftime('%d %B %Y')
    pdf.set_font('Helvetica', 'B', 20)
    pdf.set_text_color(13, 71, 161)
    pdf.ln(5)
    pdf.cell(0, 12, 'LAPORAN AUDIT KEPATUHAN', align='C', new_x='LMARGIN', new_y='NEXT')
    pdf.set_font('Helvetica', 'B', 14)
    pdf.set_text_color(30, 30, 30)
    pdf.cell(0, 8, 'POJK AI-AUDITOR', align='C', new_x='LMARGIN', new_y='NEXT')
    pdf.ln(3)
    pdf.set_draw_color(13, 71, 161)
    pdf.set_line_width(0.8)
    pdf.line(20, pdf.get_y(), 190, pdf.get_y())
    pdf.set_line_width(0.2)
    pdf.ln(5)

    info = [
        ('Nama Bank / Entitas', nama_bank or '-'),
        ('Regulasi POJK', nama_pojk or '-'),
        ('Tanggal Audit', tgl),
        ('Metode Analisis', 'Semantic Similarity AI (Sentence Transformers)'),
    ]
    for label, nilai in info:
        pdf.set_font('Helvetica', 'B', 10)
        pdf.set_text_color(50, 50, 50)
        pdf.cell(60, 7, f'{label}:', new_x='RIGHT', new_y='LAST')
        pdf.set_font('Helvetica', '', 10)
        pdf.cell(0, 7, nilai, new_x='LMARGIN', new_y='NEXT')
    pdf.ln(5)

    pdf.judul_seksi('Ringkasan Eksekutif')
    warna_map = {'Patuh':(200,230,201),'Berisiko':(255,249,196),'Tidak Patuh':(255,205,210)}
    kartu = [
        ('Total Klausul', ringkasan['total'], 220, 230, 240),
        ('Patuh', ringkasan['patuh'], 200, 230, 201),
        ('Berisiko', ringkasan['berisiko'], 255, 249, 196),
        ('Tidak Patuh', ringkasan['tidak_patuh'], 255, 205, 210),
    ]
    y_kartu = pdf.get_y()
    for i, (label, nilai, r, g, b) in enumerate(kartu):
        pdf.set_xy(20 + i*43, y_kartu)
        pdf.set_fill_color(r, g, b)
        x, y = pdf.get_x(), pdf.get_y()
        pdf.rect(x, y, 40, 20, 'F')
        pdf.set_font('Helvetica', 'B', 16)
        pdf.set_text_color(50, 50, 50)
        pdf.set_xy(x, y+2)
        pdf.cell(40, 8, str(nilai), align='C')
        pdf.set_font('Helvetica', '', 8)
        pdf.set_xy(x, y+11)
        pdf.cell(40, 6, label, align='C')
    pdf.ln(25)

    pdf.set_font('Helvetica', '', 10)
    pdf.set_text_color(50, 50, 50)
    interpretasi = (
        f"Berdasarkan analisis AI terhadap {ringkasan['total']} klausul SOP bank, "
        f"ditemukan {ringkasan['patuh']} klausul ({ringkasan['pct_patuh']}%) telah memenuhi ketentuan POJK, "
        f"{ringkasan['berisiko']} klausul ({ringkasan['pct_berisiko']}%) berpotensi berisiko, dan "
        f"{ringkasan['tidak_patuh']} klausul ({ringkasan['pct_tidak']}%) tidak sesuai ketentuan. "
        f"Tingkat risiko kepatuhan: {ringkasan.get('tingkat_risiko','N/A').upper()}."
    )
    pdf.multi_cell(0, 6, interpretasi)
    pdf.ln(4)

    pdf.add_page()
    pdf.judul_seksi('Detail Hasil Audit per Klausul')
    col_w = [12, 35, 22, 22, 22, 57]
    headers = ['No', 'Klausul SOP', 'Pasal POJK', 'Skor', 'Status', 'Rekomendasi']
    pdf.set_font('Helvetica', 'B', 8)
    pdf.set_fill_color(33, 33, 33)
    pdf.set_text_color(255, 255, 255)
    for w, h in zip(col_w, headers):
        pdf.cell(w, 8, h, border=1, fill=True, align='C')
    pdf.ln()

    for i, item in enumerate(hasil_klasifikasi, 1):
        status = item['status']
        warna = warna_map.get(status, (255, 255, 255))
        pdf.set_fill_color(*warna)
        pdf.set_text_color(30, 30, 30)
        pdf.set_font('Helvetica', '', 7)
        rek_txt = item['rekomendasi'][:80] + '...' if len(item['rekomendasi']) > 80 else item['rekomendasi']
        baris = [str(i), str(item['klausul'])[:30], str(item['pasal_terbaik'])[:20],
                 f"{item['skor_similarity']:.4f}", status, rek_txt]
        for w, val in zip(col_w, baris):
            pdf.cell(w, 7, val, border=1, fill=True, align='C' if w<=22 else 'L')
        pdf.ln()

    pdf.output(path_output)
    print(f"Laporan PDF berhasil: {path_output}")
    return path_output

if __name__ == "__main__":
    import sys
    sys.path.insert(0, '/home/claude')
    from klasifikasi import klasifikasi_semua, ringkasan_eksekutif
    hasil_dummy = [
        {'klausul':'Klausul 1.1','isi_sop':'Bank melakukan verifikasi dokumen debitur.',
         'pasal_terbaik':'Pasal 4','isi_pojk':'Bank wajib menganalisis debitur.',
         'skor_similarity':0.82,'top3_referensi':[]},
        {'klausul':'Klausul 2.3','isi_sop':'Pencairan setelah persetujuan komite.',
         'pasal_terbaik':'Pasal 7','isi_pojk':'Pencairan hanya setelah dokumen lengkap.',
         'skor_similarity':0.61,'top3_referensi':[]},
        {'klausul':'Klausul 3.1','isi_sop':'Nasabah mengisi formulir aplikasi.',
         'pasal_terbaik':'Pasal 12','isi_pojk':'Bank wajib mengelola risiko kredit.',
         'skor_similarity':0.35,'top3_referensi':[]},
    ]
    hasil = klasifikasi_semua(hasil_dummy)
    stats = ringkasan_eksekutif(hasil)
    buat_laporan_pdf(hasil, stats, "Bank Contoh Tbk", "POJK No. 40/POJK.03/2019", "/home/claude/Laporan_Test.pdf")