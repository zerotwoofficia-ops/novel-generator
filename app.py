"""
Novel Generator — Web App (Streamlit)
======================================
Versi web dari novel_generator.py supaya bisa dipakai dari browser
(termasuk HP) tanpa command line, dan bisa di-deploy gratis ke
Streamlit Community Cloud.

Cara pakai lokal (opsional, buat testing sebelum deploy):
    pip install streamlit google-generativeai --break-system-packages
    streamlit run app.py

Cara deploy gratis: lihat DEPLOY.md
"""

import io
import json
import zipfile
import time
import streamlit as st

st.set_page_config(page_title="Novel Generator - Story Bible", page_icon="📖", layout="wide")

MODEL_OPTIONS = ["gemini-2.0-flash", "gemini-2.5-flash", "gemini-2.5-pro"]

DEFAULT_BIBLE = {
    "judul": "Jas Beraroma Vanilla",
    "premis": "Naya, istri setia yang mengorbankan segalanya untuk suaminya Arya, menemukan bukti perselingkuhan suaminya dengan adik sepupunya sendiri yang tinggal serumah, Rika, yang ternyata sedang hamil.",
    "tokoh": {
        "Naya": {
            "peran": "tokoh utama, istri",
            "watak": "penyabar, pekerja keras, penuh pengorbanan, mulai naik kecurigaannya",
            "pekerjaan": "staf admin perusahaan ekspedisi",
            "hubungan": "menikah 7 tahun dengan Arya, belum punya anak, sepupu dari Rika"
        },
        "Arya (Mas Arya)": {
            "peran": "suami, tokoh antagonis diam-diam",
            "watak": "biasanya tenang dan sabar di depan Naya, mulai defensif dan mudah marah ketika dicurigai",
            "hubungan": "suami Naya, diam-diam berselingkuh dengan Rika"
        },
        "Rika": {
            "peran": "adik sepupu Naya, selingkuhan Arya",
            "latar": "dari kampung, tinggal 3 tahun di paviliun belakang rumah, baru wisuda, hamil 3 bulan (anak Arya)"
        }
    },
    "timeline": [
        "Naya dan Arya menikah 7 tahun lalu, belum punya anak meski sudah program kehamilan",
        "Rika tinggal serumah 3 tahun, dibiayai kuliahnya oleh Naya",
        "Malam ini: Arya pulang dengan jas berbau parfum wanita, bereaksi marah saat ditanya"
    ],
    "aturan_dunia": [
        "Setting realis kontemporer Indonesia (Jakarta), tidak ada elemen fantasi",
        "POV orang pertama, bisa bergantian per bab sesuai outline"
    ]
}
DEFAULT_VOICE = [
    "Naluri seorang istri jarang meleset. Dan malam ini, naluriku berteriak keras memperingatkanku.",
    "Ponsel di tanganku merosot, terlepas begitu saja dari genggamanku dan jatuh menghantam karpet tebal."
]
DEFAULT_OUTLINE = [
    {"nomor": 1, "judul": "Jas Beraroma Vanilla", "target_kata": 1200,
     "outline": "POV Naya. Beat 1: rutinitas rumah tangga, 7 tahun menikah, biayai kuliah Rika. Beat 2: Arya pulang, jas berbau parfum wanita. Beat 3: Naya tanya halus, Arya membentak. Beat 4: ponsel Arya tertinggal tak terkunci. Beat 5: temukan notifikasi belanja kalung emas untuk Rika, kata 'jagoan kita'. Beat 6: cliffhanger, pintu kamar mandi mulai terbuka."},
]

CHAPTER_SYSTEM_INSTRUCTION = """Kamu adalah ghostwriter novel populer Indonesia untuk platform baca novel (KBM App, GoodNovel, dsb).

ATURAN WAJIB:
1. Ikuti STORY BIBLE dengan ketat. JANGAN ubah nama tokoh, ciri fisik, hubungan, atau kejadian yang sudah ditetapkan.
2. JANGAN memperkenalkan kejadian besar yang bertentangan dengan timeline yang sudah ada.
3. Tulis senatural mungkin, hindari pola robotik: jangan tumpuk adjektiva berlebihan, jangan selalu kasih tag dialog ("ucapnya lirih"), jangan sebut nama lengkap berulang-ulang, hindari metafora klise.
4. Ikuti arahan pace/cliffhanger dari outline bab secara spesifik.
5. Panjang bab sesuai target kata yang diminta.
6. HANYA tulis isi bab dalam Bahasa Indonesia, tanpa judul "Bab X", tanpa komentar di luar cerita.
"""


def format_story_bible(bible: dict) -> str:
    lines = []
    if bible.get("judul"):
        lines.append(f"JUDUL NOVEL: {bible['judul']}")
    if bible.get("premis"):
        lines.append(f"PREMIS: {bible['premis']}")
    if bible.get("tokoh"):
        lines.append("\n=== DAFTAR TOKOH (WAJIB KONSISTEN) ===")
        for nama, info in bible["tokoh"].items():
            detail = "; ".join(f"{k}: {v}" for k, v in info.items())
            lines.append(f"- {nama}: {detail}")
    if bible.get("timeline"):
        lines.append("\n=== KEJADIAN PENTING YANG SUDAH TERJADI (JANGAN DIULANG/DIBANTAH) ===")
        for i, event in enumerate(bible["timeline"], 1):
            lines.append(f"{i}. {event}")
    if bible.get("aturan_dunia"):
        lines.append("\n=== ATURAN/SETTING DUNIA CERITA ===")
        for rule in bible["aturan_dunia"]:
            lines.append(f"- {rule}")
    return "\n".join(lines)


def format_voice_sample(voice_samples: list) -> str:
    if not voice_samples:
        return ""
    joined = "\n\n---\n\n".join(voice_samples)
    return f"\n=== CONTOH GAYA BAHASA (TIRU NADA/RITME, JANGAN JIPLAK KALIMATNYA) ===\n{joined}\n=== AKHIR CONTOH ===\n"


def build_chapter_prompt(bible, voice_samples, prev_summaries, chapter_outline, target_words):
    bible_text = format_story_bible(bible)
    voice_text = format_voice_sample(voice_samples)
    summary_text = ""
    if prev_summaries:
        summary_text = "\n=== RINGKASAN BAB-BAB SEBELUMNYA ===\n"
        for s in prev_summaries:
            summary_text += f"- Bab {s['bab']}: {s['ringkasan']}\n"
    return f"""{bible_text}
{voice_text}
{summary_text}

=== ARAHAN BAB YANG AKAN DITULIS ===
{chapter_outline}

Target panjang: sekitar {target_words} kata.

Tulis isi babnya sekarang, langsung mulai dari narasi (tanpa preamble)."""


def build_extraction_prompt(chapter_text, bible):
    bible_text = format_story_bible(bible)
    return f"""Story bible yang sudah ada:
{bible_text}

Bab novel yang BARU SAJA ditulis:
---
{chapter_text}
---

Ekstrak fakta BARU dari bab ini yang belum ada di story bible (tokoh baru, perubahan hubungan, kejadian penting baru).
JANGAN ulangi fakta yang sudah ada.

Balas HANYA JSON valid, tanpa teks lain, tanpa markdown fence:
{{
  "tokoh_baru": {{"Nama Tokoh": {{"ciri": "...", "watak": "...", "hubungan": "..."}}}},
  "kejadian_baru": ["kejadian 1", "kejadian 2"],
  "ringkasan_bab": "ringkasan 2-3 kalimat"
}}
Jika tidak ada tokoh baru, gunakan {{}}. Jika tidak ada kejadian baru, gunakan []."""


def call_gemini(api_key, model_name, prompt, system_instruction=None, retries=3):
    import google.generativeai as genai
    genai.configure(api_key=api_key)
    m = genai.GenerativeModel(model_name, system_instruction=system_instruction)
    last_err = None
    for attempt in range(retries):
        try:
            response = m.generate_content(prompt)
            return response.text
        except Exception as e:
            last_err = e
            time.sleep(3)
    raise RuntimeError(f"Gagal memanggil Gemini API setelah {retries}x percobaan: {last_err}")


# ---------------------------------------------------------------------
# SESSION STATE INIT
# ---------------------------------------------------------------------
if "bible" not in st.session_state:
    st.session_state.bible = json.loads(json.dumps(DEFAULT_BIBLE))
if "voice_samples" not in st.session_state:
    st.session_state.voice_samples = list(DEFAULT_VOICE)
if "outline" not in st.session_state:
    st.session_state.outline = [dict(x) for x in DEFAULT_OUTLINE]
if "chapters" not in st.session_state:
    st.session_state.chapters = {}  # bab_no (str) -> text
if "prev_summaries" not in st.session_state:
    st.session_state.prev_summaries = []  # list of {bab, ringkasan}

# ---------------------------------------------------------------------
# SIDEBAR
# ---------------------------------------------------------------------
with st.sidebar:
    st.header("⚙️ Pengaturan")
    api_key = st.text_input("Gemini API Key", type="password",
                             help="Ambil gratis di aistudio.google.com/apikey. Key ini TIDAK disimpan di server, hanya dipakai selama sesi browser Anda.")
    model_name = st.selectbox("Model", MODEL_OPTIONS, index=0)
    st.caption("gemini-2.0-flash / 2.5-flash: cepat & free tier longgar. 2.5-pro: kualitas lebih tinggi, kuota gratis lebih ketat.")

    st.divider()
    st.header("💾 Simpan / Muat Project")
    st.caption("Server ini TIDAK menyimpan data Anda secara permanen — download project sebelum menutup tab, dan upload lagi kalau mau lanjut nanti.")

    export_data = {
        "story_bible": st.session_state.bible,
        "voice_samples": {"samples": st.session_state.voice_samples},
        "chapter_outline": {"bab": st.session_state.outline},
        "chapters": st.session_state.chapters,
        "progress": {"ringkasan_bab": st.session_state.prev_summaries},
    }
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("story_bible.json", json.dumps(export_data["story_bible"], ensure_ascii=False, indent=2))
        zf.writestr("voice_samples.json", json.dumps(export_data["voice_samples"], ensure_ascii=False, indent=2))
        zf.writestr("chapter_outline.json", json.dumps(export_data["chapter_outline"], ensure_ascii=False, indent=2))
        zf.writestr("progress.json", json.dumps(export_data["progress"], ensure_ascii=False, indent=2))
        for bab_no, text in st.session_state.chapters.items():
            zf.writestr(f"chapters/bab_{int(bab_no):03d}.txt", text)
    st.download_button("⬇️ Download Project (.zip)", data=buf.getvalue(),
                        file_name="novel_project.zip", mime="application/zip", use_container_width=True)

    uploaded = st.file_uploader("⬆️ Upload Project (.zip)", type="zip")
    if uploaded is not None and st.button("Muat project ini", use_container_width=True):
        with zipfile.ZipFile(uploaded) as zf:
            names = zf.namelist()
            if "story_bible.json" in names:
                st.session_state.bible = json.loads(zf.read("story_bible.json"))
            if "voice_samples.json" in names:
                st.session_state.voice_samples = json.loads(zf.read("voice_samples.json")).get("samples", [])
            if "chapter_outline.json" in names:
                st.session_state.outline = json.loads(zf.read("chapter_outline.json")).get("bab", [])
            if "progress.json" in names:
                st.session_state.prev_summaries = json.loads(zf.read("progress.json")).get("ringkasan_bab", [])
            chapters = {}
            for n in names:
                if n.startswith("chapters/") and n.endswith(".txt"):
                    bab_no = str(int(n.split("bab_")[1].split(".")[0]))
                    chapters[bab_no] = zf.read(n).decode("utf-8")
            st.session_state.chapters = chapters
        st.success("Project dimuat!")
        st.rerun()

st.title("📖 Novel Generator — Story Bible System")
st.caption("Story bible + voice sample + ringkasan bab terakhir disuntikkan tiap generate, supaya karakter & alur tetap konsisten sampai bab 40-50+.")

tab1, tab2, tab3, tab4 = st.tabs(["📚 Story Bible", "🎨 Gaya Bahasa", "📝 Outline Bab", "🚀 Generate"])

# ---------------------------------------------------------------------
# TAB 1: STORY BIBLE
# ---------------------------------------------------------------------
with tab1:
    col1, col2 = st.columns(2)
    with col1:
        st.session_state.bible["judul"] = st.text_input("Judul Novel", st.session_state.bible.get("judul", ""))
    with col2:
        pass
    st.session_state.bible["premis"] = st.text_area("Premis singkat", st.session_state.bible.get("premis", ""), height=80)

    st.subheader("Daftar Tokoh")
    st.caption("Nama tokoh + detail (peran, watak, ciri fisik, hubungan, dll — bebas, dipisah baris).")
    tokoh = st.session_state.bible.get("tokoh", {})
    tokoh_names = list(tokoh.keys())
    for nama in tokoh_names:
        with st.expander(f"👤 {nama}", expanded=False):
            new_name = st.text_input("Nama", nama, key=f"nama_{nama}")
            detail_text = "\n".join(f"{k}: {v}" for k, v in tokoh[nama].items())
            new_detail = st.text_area("Detail (format `label: isi`, satu per baris)", detail_text, key=f"detail_{nama}", height=100)
            colA, colB = st.columns([1, 1])
            with colA:
                if st.button("💾 Simpan", key=f"save_{nama}"):
                    parsed = {}
                    for line in new_detail.splitlines():
                        if ":" in line:
                            k, v = line.split(":", 1)
                            parsed[k.strip()] = v.strip()
                    if new_name != nama:
                        del st.session_state.bible["tokoh"][nama]
                    st.session_state.bible["tokoh"][new_name] = parsed
                    st.rerun()
            with colB:
                if st.button("🗑️ Hapus", key=f"del_{nama}"):
                    del st.session_state.bible["tokoh"][nama]
                    st.rerun()

    with st.form("tambah_tokoh", clear_on_submit=True):
        st.write("Tambah tokoh baru")
        new_nama = st.text_input("Nama tokoh baru")
        new_det = st.text_area("Detail (format `label: isi`, satu per baris)", height=80,
                                placeholder="peran: sahabat tokoh utama\nwatak: ceria, blak-blakan")
        if st.form_submit_button("➕ Tambah Tokoh"):
            if new_nama:
                parsed = {}
                for line in new_det.splitlines():
                    if ":" in line:
                        k, v = line.split(":", 1)
                        parsed[k.strip()] = v.strip()
                st.session_state.bible.setdefault("tokoh", {})[new_nama] = parsed
                st.rerun()

    st.subheader("Timeline Kejadian Penting")
    timeline_text = "\n".join(st.session_state.bible.get("timeline", []))
    new_timeline = st.text_area("Satu kejadian per baris", timeline_text, height=150,
                                 help="Ini daftar fakta yang WAJIB tidak dibantah/diulang AI di bab berikutnya.")
    st.session_state.bible["timeline"] = [l.strip() for l in new_timeline.splitlines() if l.strip()]

    st.subheader("Aturan / Setting Dunia Cerita")
    rules_text = "\n".join(st.session_state.bible.get("aturan_dunia", []))
    new_rules = st.text_area("Satu aturan per baris", rules_text, height=80)
    st.session_state.bible["aturan_dunia"] = [l.strip() for l in new_rules.splitlines() if l.strip()]

    with st.expander("🔍 Lihat teks story bible mentah (yang dikirim ke AI)"):
        st.code(format_story_bible(st.session_state.bible))

# ---------------------------------------------------------------------
# TAB 2: VOICE
# ---------------------------------------------------------------------
with tab2:
    st.caption("Paste 2-4 potongan kalimat/paragraf dari naskah ANDA SENDIRI yang sudah bagus, supaya AI meniru nada tulisan Anda (bukan menjiplak kalimatnya).")
    voice_text = "\n\n---\n\n".join(st.session_state.voice_samples)
    new_voice = st.text_area("Contoh gaya bahasa (pisahkan tiap contoh dengan baris berisi `---`)",
                              voice_text, height=300)
    st.session_state.voice_samples = [s.strip() for s in new_voice.split("---") if s.strip()]

# ---------------------------------------------------------------------
# TAB 3: OUTLINE
# ---------------------------------------------------------------------
with tab3:
    st.caption("Ini bagian PALING PENTING — makin detail arahan per bab (beat-per-beat), makin kecil kemungkinan AI mengarang sendiri.")
    st.data_editor(
        st.session_state.outline,
        num_rows="dynamic",
        column_config={
            "nomor": st.column_config.NumberColumn("No. Bab", min_value=1, step=1),
            "judul": st.column_config.TextColumn("Judul Bab"),
            "target_kata": st.column_config.NumberColumn("Target Kata", min_value=200, step=100),
            "outline": st.column_config.TextColumn("Outline / Beat-per-beat", width="large"),
        },
        key="outline_editor",
        use_container_width=True,
    )
    st.session_state.outline = st.session_state["outline_editor"]

# ---------------------------------------------------------------------
# TAB 4: GENERATE
# ---------------------------------------------------------------------
with tab4:
    if not api_key:
        st.warning("Masukkan Gemini API Key di sidebar dulu (gratis di aistudio.google.com/apikey).")

    outline_sorted = sorted(st.session_state.outline, key=lambda x: x.get("nomor", 0))
    done_nos = set(st.session_state.chapters.keys())

    colA, colB = st.columns(2)
    with colA:
        bab_options = [b["nomor"] for b in outline_sorted]
        selected = st.multiselect("Pilih bab yang mau di-generate", bab_options, default=bab_options)
    with colB:
        st.metric("Bab sudah jadi", f"{len(done_nos)} / {len(outline_sorted)}")

    if st.button("🚀 Generate Bab Terpilih", type="primary", disabled=not api_key):
        progress_bar = st.progress(0.0)
        status = st.empty()
        for i, bab_info in enumerate(outline_sorted):
            bab_no = bab_info["nomor"]
            if bab_no not in selected:
                continue
            status.info(f"Menulis Bab {bab_no}: {bab_info.get('judul', '')} ...")
            recent_summaries = st.session_state.prev_summaries[-3:]
            prompt = build_chapter_prompt(
                st.session_state.bible, st.session_state.voice_samples,
                recent_summaries, bab_info["outline"], bab_info.get("target_kata", 1200)
            )
            try:
                chapter_text = call_gemini(api_key, model_name, prompt, system_instruction=CHAPTER_SYSTEM_INSTRUCTION)
            except Exception as e:
                st.error(f"Bab {bab_no} gagal: {e}")
                continue

            st.session_state.chapters[str(bab_no)] = chapter_text

            status.info(f"Bab {bab_no} selesai, mengekstrak fakta baru untuk story bible...")
            try:
                extraction_raw = call_gemini(api_key, model_name, build_extraction_prompt(chapter_text, st.session_state.bible))
                cleaned = extraction_raw.strip()
                if cleaned.startswith("```"):
                    cleaned = cleaned.split("```")[1]
                    if cleaned.startswith("json"):
                        cleaned = cleaned[4:]
                extracted = json.loads(cleaned)
                st.session_state.bible.setdefault("tokoh", {})
                for nama, info in extracted.get("tokoh_baru", {}).items():
                    if nama not in st.session_state.bible["tokoh"]:
                        st.session_state.bible["tokoh"][nama] = info
                st.session_state.bible.setdefault("timeline", [])
                st.session_state.bible["timeline"].extend(extracted.get("kejadian_baru", []))
                ringkasan = extracted.get("ringkasan_bab", "")
            except Exception as e:
                ringkasan = chapter_text[:300]
                st.warning(f"Bab {bab_no}: gagal ekstrak fakta otomatis ({e}), story bible tidak di-update untuk bab ini.")

            st.session_state.prev_summaries.append({"bab": bab_no, "ringkasan": ringkasan})
            progress_bar.progress((i + 1) / len(outline_sorted))
            time.sleep(1)
        status.success("Selesai generate semua bab yang dipilih!")
        st.rerun()

    st.divider()
    st.subheader("📄 Hasil Bab")
    for bab_info in outline_sorted:
        bab_no = str(bab_info["nomor"])
        if bab_no in st.session_state.chapters:
            with st.expander(f"Bab {bab_no}: {bab_info.get('judul', '')} ({len(st.session_state.chapters[bab_no].split())} kata)"):
                edited = st.text_area("Isi bab (bisa diedit manual)", st.session_state.chapters[bab_no],
                                       height=400, key=f"chaptxt_{bab_no}")
                st.session_state.chapters[bab_no] = edited
                st.download_button("⬇️ Download bab ini (.txt)", edited,
                                    file_name=f"bab_{int(bab_no):03d}.txt", key=f"dl_{bab_no}")
