# ============================================================
#  POJK AI-AUDITOR — Layer 5b: Dashboard Streamlit
#  File: dashboard.py
#  Cara jalankan: streamlit run dashboard.py
# ============================================================

import streamlit as st
import pandas as pd
import plotly.graph_objects as go
import plotly.express as px
import tempfile, os, io
from datetime import datetime

# Import modul project
from ambil_teks   import proses_pdf
from ai_engine    import load_model, cocokkan_sop_vs_pojk
from klasifikasi  import klasifikasi_semua, ringkasan_eksekutif, ke_dataframe
from buat_laporan import buat_laporan_pdf

# ============================================================
# KONFIGURASI HALAMAN
# ============================================================

st.set_page_config(
    page_title="POJK AI-Auditor",
    page_icon="⚖️",
    layout="wide",
    initial_sidebar_state="expanded"
)

st.markdown("""
<style>
    .metric-card {
        background: linear-gradient(135deg, #1a237e, #283593);
        padding: 18px; border-radius: 12px;
        color: white; text-align: center;
    }
    .metric-label { font-size: 12px; opacity: 0.85; margin-bottom: 4px; }
    .metric-value { font-size: 28px; font-weight: bold; }
    .patuh    { background: #1B5E20; }
    .berisiko { background: #F57F17; }
    .tidak    { background: #B71C1C; }
    .section-title {
        font-size: 17px; font-weight: bold; color: #1a237e;
        border-left: 4px solid #1a237e;
        padding-left: 10px; margin: 20px 0 10px 0;
    }
    div[data-testid="stDataFrame"] { border-radius: 8px; }
</style>
""", unsafe_allow_html=True)

# ============================================================
# SIDEBAR
# ============================================================

with st.sidebar:
    st.markdown("## ⚖️ POJK AI-Auditor")
    st.markdown("*Sistem Audit Kepatuhan Berbasis AI*")
    st.markdown("---")

    st.markdown("### 📤 Upload Dokumen")
    nama_bank = st.text_input("Nama Bank / Entitas", placeholder="contoh: Bank Rakyat Indonesia")
    nama_pojk = st.text_input("Nomor / Nama POJK", placeholder="contoh: POJK No. 40/POJK.03/2019")

    file_sop  = st.file_uploader("PDF SOP Bank", type=['pdf'],
                                  help="Upload SOP / kebijakan internal bank")
    file_pojk = st.file_uploader("PDF POJK", type=['pdf'],
                                  help="Upload peraturan POJK yang relevan")

    st.markdown("---")
    st.markdown("### ⚙️ Pengaturan Threshold")
    threshold_patuh    = st.slider("Threshold Patuh",    0.5, 1.0, 0.70, 0.05)
    threshold_berisiko = st.slider("Threshold Berisiko", 0.3, 0.7, 0.50, 0.05)

    st.markdown("---")
    tombol_analisis = st.button("🔍 Mulai Analisis AI", type="primary", use_container_width=True)

    st.markdown("---")
    st.markdown("**ℹ️ Cara pakai:**")
    st.caption("1. Isi nama bank & POJK\n2. Upload kedua file PDF\n3. Klik Mulai Analisis\n4. Download laporan PDF")

# ============================================================
# MAIN CONTENT
# ============================================================

st.title("⚖️ POJK AI-Auditor")
st.markdown("**Dashboard Audit Kepatuhan Regulasi OJK Berbasis AI**")
st.markdown("---")

# Load model AI (cache agar tidak reload setiap kali)
@st.cache_resource
def get_model():
    return load_model()

# ============================================================
# STATE: simpan hasil analisis agar tidak hilang
# ============================================================

if 'hasil_analisis'  not in st.session_state: st.session_state.hasil_analisis  = None
if 'ringkasan'       not in st.session_state: st.session_state.ringkasan        = None
if 'df_hasil'        not in st.session_state: st.session_state.df_hasil         = None

# ============================================================
# PROSES ANALISIS
# ============================================================

if tombol_analisis:
    if not file_sop or not file_pojk:
        st.error("❌ Mohon upload kedua file PDF terlebih dahulu!")
    else:
        with st.spinner("⏳ Memproses... Mohon tunggu"):

            # Simpan PDF ke file temporary
            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as f_sop:
                f_sop.write(file_sop.read())
                path_sop = f_sop.name

            with tempfile.NamedTemporaryFile(delete=False, suffix='.pdf') as f_pojk:
                f_pojk.write(file_pojk.read())
                path_pojk = f_pojk.name

            try:
                # Layer 1-2: Ekstraksi teks
                st.info("📄 Mengekstrak teks dari PDF...")
                klausul_sop, pasal_pojk = proses_pdf(path_sop, path_pojk)

                if not klausul_sop or not pasal_pojk:
                    st.error("❌ Gagal mengekstrak teks. Pastikan PDF tidak terkunci.")
                else:
                    # Layer 3: AI matching
                    st.info("🤖 Menjalankan analisis AI...")
                    model = get_model()
                    hasil_cocok = cocokkan_sop_vs_pojk(model, klausul_sop, pasal_pojk)

                    # Layer 4: Klasifikasi
                    st.info("📊 Mengklasifikasikan hasil...")

                    # Terapkan threshold dari sidebar
                    import klasifikasi as kls
                    kls.THRESHOLD_PATUH    = threshold_patuh
                    kls.THRESHOLD_BERISIKO = threshold_berisiko

                    hasil_klas = klasifikasi_semua(hasil_cocok)
                    stats      = ringkasan_eksekutif(hasil_klas)
                    df         = ke_dataframe(hasil_klas)

                    # Simpan ke session state
                    st.session_state.hasil_analisis = hasil_klas
                    st.session_state.ringkasan      = stats
                    st.session_state.df_hasil       = df

                    st.success("✅ Analisis selesai!")

            finally:
                os.unlink(path_sop)
                os.unlink(path_pojk)

# ============================================================
# TAMPILKAN HASIL
# ============================================================

if st.session_state.hasil_analisis:
    hasil = st.session_state.hasil_analisis
    stats = st.session_state.ringkasan
    df    = st.session_state.df_hasil

    # ---- KARTU METRIK ----
    c1, c2, c3, c4, c5 = st.columns(5)
    with c1:
        st.markdown(f"""<div class="metric-card">
            <div class="metric-label">Total Klausul</div>
            <div class="metric-value">{stats['total']}</div>
        </div>""", unsafe_allow_html=True)
    with c2:
        st.markdown(f"""<div class="metric-card patuh">
            <div class="metric-label">✅ Patuh</div>
            <div class="metric-value">{stats['patuh']}</div>
        </div>""", unsafe_allow_html=True)
    with c3:
        st.markdown(f"""<div class="metric-card berisiko">
            <div class="metric-label">⚠️ Berisiko</div>
            <div class="metric-value">{stats['berisiko']}</div>
        </div>""", unsafe_allow_html=True)
    with c4:
        st.markdown(f"""<div class="metric-card tidak">
            <div class="metric-label">❌ Tidak Patuh</div>
            <div class="metric-value">{stats['tidak_patuh']}</div>
        </div>""", unsafe_allow_html=True)
    with c5:
        warna_risiko = {"Rendah":"#1B5E20","Sedang":"#F57F17","Tinggi":"#B71C1C"}
        w = warna_risiko.get(stats['tingkat_risiko'], '#1a237e')
        st.markdown(f"""<div class="metric-card" style="background:{w}">
            <div class="metric-label">Tingkat Risiko</div>
            <div class="metric-value" style="font-size:20px">{stats['tingkat_risiko']}</div>
        </div>""", unsafe_allow_html=True)

    st.markdown("<br>", unsafe_allow_html=True)

    # ---- GRAFIK ----
    col_a, col_b = st.columns(2)

    with col_a:
        st.markdown('<div class="section-title">Proporsi Kepatuhan</div>', unsafe_allow_html=True)
        fig_pie = go.Figure(go.Pie(
            labels=['Patuh', 'Berisiko', 'Tidak Patuh'],
            values=[stats['patuh'], stats['berisiko'], stats['tidak_patuh']],
            marker_colors=['#2E7D32', '#F9A825', '#C62828'],
            hole=0.4,
            textinfo='label+percent',
            hoverinfo='label+value'
        ))
        fig_pie.update_layout(height=300, margin=dict(l=0,r=0,t=10,b=0),
                              showlegend=False)
        st.plotly_chart(fig_pie, use_container_width=True)

    with col_b:
        st.markdown('<div class="section-title">Distribusi Skor Similarity</div>', unsafe_allow_html=True)
        skor_list = [h['skor_similarity'] for h in hasil]
        fig_hist = go.Figure(go.Histogram(
            x=skor_list, nbinsx=20,
            marker_color='#1a237e', opacity=0.8
        ))
        fig_hist.add_vline(x=threshold_patuh,    line_dash="dash", line_color="green",
                           annotation_text=f"Patuh ({threshold_patuh})")
        fig_hist.add_vline(x=threshold_berisiko, line_dash="dash", line_color="orange",
                           annotation_text=f"Berisiko ({threshold_berisiko})")
        fig_hist.update_layout(height=300, margin=dict(l=0,r=0,t=10,b=0),
                               xaxis_title="Skor Similarity", yaxis_title="Jumlah Klausul")
        st.plotly_chart(fig_hist, use_container_width=True)

    # ---- TABEL HASIL ----
    st.markdown('<div class="section-title">Tabel Hasil Audit Lengkap</div>', unsafe_allow_html=True)

    # Filter
    filter_col1, filter_col2 = st.columns([1, 3])
    with filter_col1:
        filter_status = st.selectbox("Filter Status",
            ["Semua", "✅ Patuh", "⚠️ Berisiko", "❌ Tidak Patuh"])
    with filter_col2:
        cari = st.text_input("Cari klausul...", placeholder="ketik nama klausul")

    df_tampil = df.copy()
    if filter_status != "Semua":
        df_tampil = df_tampil[df_tampil['Status'].str.contains(filter_status.split()[-1])]
    if cari:
        df_tampil = df_tampil[df_tampil['Klausul SOP'].str.contains(cari, case=False)]

    # Warnai baris berdasarkan status
    def warnai_baris(row):
        if 'Patuh' in row['Status'] and 'Tidak' not in row['Status']:
            return ['background-color: #E8F5E9'] * len(row)
        elif 'Berisiko' in row['Status']:
            return ['background-color: #FFFDE7'] * len(row)
        elif 'Tidak Patuh' in row['Status']:
            return ['background-color: #FFEBEE'] * len(row)
        return [''] * len(row)

    st.dataframe(
        df_tampil.style.apply(warnai_baris, axis=1),
        use_container_width=True,
        height=400
    )
    st.caption(f"Menampilkan {len(df_tampil)} dari {len(df)} klausul")

    # ---- DETAIL KLAUSUL BERMASALAH ----
    bermasalah = [h for h in hasil if h['status'] in ('Berisiko', 'Tidak Patuh')]
    if bermasalah:
        st.markdown('<div class="section-title">Detail Klausul yang Perlu Perhatian</div>',
                    unsafe_allow_html=True)
        for item in bermasalah:
            warna = "#FFF9C4" if item['status'] == 'Berisiko' else "#FFCDD2"
            with st.expander(
                f"{item['emoji']} {item['klausul']} — {item['status']} "
                f"(Skor: {item['skor_similarity']:.4f})"
            ):
                col1, col2 = st.columns(2)
                with col1:
                    st.markdown("**Isi Klausul SOP Bank:**")
                    st.info(item['isi_sop'])
                with col2:
                    st.markdown(f"**Pasal POJK Terkait: {item['pasal_terbaik']}**")
                    st.info(item['isi_pojk'])
                st.markdown("**Rekomendasi:**")
                st.warning(item['rekomendasi'])

    # ---- EXPORT PDF ----
    st.markdown("---")
    st.markdown('<div class="section-title">Export Laporan</div>', unsafe_allow_html=True)

    if st.button("📄 Generate & Download Laporan PDF", type="primary"):
        with st.spinner("Membuat laporan PDF..."):
            path_pdf = os.path.join(tempfile.gettempdir(), "Laporan_Audit_POJK.pdf")
            buat_laporan_pdf(
                hasil, stats,
                nama_bank=nama_bank or "Tidak disebutkan",
                nama_pojk=nama_pojk or "Tidak disebutkan",
                path_output=path_pdf
            )
            with open(path_pdf, 'rb') as f:
                st.download_button(
                    label="⬇️ Klik di sini untuk download PDF",
                    data=f.read(),
                    file_name=f"Laporan_Audit_POJK_{datetime.now().strftime('%Y%m%d_%H%M')}.pdf",
                    mime="application/pdf"
                )

else:
    # Tampilan awal sebelum analisis
    st.markdown("""
    <div style="text-align:center; padding: 60px 20px; color: #78909C;">
        <div style="font-size:60px">⚖️</div>
        <h3 style="color:#1a237e">Selamat datang di POJK AI-Auditor</h3>
        <p>Upload file PDF SOP bank dan PDF POJK di sidebar kiri,<br>
        lalu klik <b>Mulai Analisis AI</b> untuk memulai audit kepatuhan.</p>
        <br>
        <table style="margin:auto; text-align:left; font-size:14px">
            <tr><td>📄</td><td>&nbsp;Upload PDF SOP bank (kebijakan internal)</td></tr>
            <tr><td>📋</td><td>&nbsp;Upload PDF POJK yang relevan</td></tr>
            <tr><td>🤖</td><td>&nbsp;AI menganalisis kemiripan makna antar pasal</td></tr>
            <tr><td>📊</td><td>&nbsp;Hasil ditampilkan: Patuh / Berisiko / Tidak Patuh</td></tr>
            <tr><td>📄</td><td>&nbsp;Download laporan PDF profesional</td></tr>
        </table>
    </div>
    """, unsafe_allow_html=True)

# Footer
st.markdown("---")
st.markdown("""<div style='text-align:center;color:#90A4AE;font-size:12px'>
⚠️ Sistem ini menggunakan AI untuk analisis kepatuhan regulasi.<br>
Hasil audit bersifat indikatif dan perlu dikonfirmasi oleh auditor berpengalaman.<br>
POJK AI-Auditor tidak menggantikan penilaian profesional auditor OJK.
</div>""", unsafe_allow_html=True)