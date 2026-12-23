import html
import re

import streamlit as st

from src.config import settings
from src.exporter import (
    export_full_report_markdown,
    export_zekai_interview_pack,
)
from src.orchestrator import CVJobMatcherOrchestrator
from src.pdf_parser import extract_text_from_pdf
from src.schemas import FullAnalysisResult

# --- SAYFA AYARLARI ---
st.set_page_config(
    page_title="CV & Job Matcher Agents",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


def _slugify(text: str) -> str:
    """Dosya adı için güvenli, küçük harfli isim üretir."""
    cleaned = re.sub(r"[^a-zA-Z0-9]+", "_", text.strip().lower()).strip("_")
    return cleaned or "analiz"


def _render_badges(
    items: list[str],
    bg_color: str,
    border_color: str,
    text_color: str,
) -> None:
    """Beceri listesini şık renkli etiketler (pills) olarak çizer."""
    if not items:
        st.caption("Bu kategoride öğe bulunamadı.")
        return

    badges_html = "".join(
        f'<span style="display:inline-block;padding:4px 10px;margin:3px 4px;'
        f'border-radius:16px;font-size:0.86rem;font-weight:500;'
        f'background:{bg_color};border:1px solid {border_color};color:{text_color};">'
        f"{html.escape(item)}</span>"
        for item in items
    )
    st.markdown(f'<div style="line-height:2.1;">{badges_html}</div>', unsafe_allow_html=True)


def _score_status(score: int) -> tuple[str, str]:
    """ATS skoruna göre kısa durum etiketi ve renk döndürür."""
    if score >= 75:
        return "Güçlü Uyum", "normal"
    if score >= 50:
        return "Orta Uyum — İyileştirilebilir", "off"
    return "Düşük Uyum — Kritik Eksikler Var", "inverse"


# --- SESSION STATE BAŞLATMA ---
if "analysis_result" not in st.session_state:
    st.session_state.analysis_result = None
if "analyzed_job_title" not in st.session_state:
    st.session_state.analyzed_job_title = "Hedef Pozisyon"


# --- SIDEBAR (SOL PANEL) ---
with st.sidebar:
    st.title("🎯 CV-Job Matcher")
    st.caption("Groq + Pydantic v2 Çoklu Ajan (Multi-Agent) Sistemi")
    st.divider()

    job_title_input = st.text_input(
        "Hedef Pozisyon Adı (Opsiyonel)",
        placeholder="Örn: Junior AI Engineer",
        help="İndirilecek rapor ve Zekai mülakat paketinin başlığında kullanılır.",
    )

    language = st.selectbox(
        "Rapor Dili",
        options=["Türkçe", "English"],
        index=0,
    )

    st.divider()
    st.subheader("🤖 Ajan Mimarisi")
    st.markdown(
        """
        1. **ATSAnalyzerAgent** — Skor, eşleşen/eksik beceriler ve red flag analizi
        2. **ResumeRewriterAgent** — STAR formatında CV madde ve özet iyileştirmesi
        3. **InterviewPrepAgent** — Eksiklere odaklı 5 teknik soru ve çalışma planı
        """
    )

    st.divider()
    st.subheader("🎙️ Zekai Köprüsü")
    st.info(
        "Analiz sonrası **Zekai Mülakat Paketi (.md)** dosyasını indirip "
        "Zekai'ye yükleyerek doğrudan bu ilana özel **sesli mülakat simülasyonu** yapabilirsin."
    )

    st.divider()
    if settings.groq_api_key:
        st.success(f"Groq API bağlı (`{settings.groq_model}`)")
    else:
        st.error("GROQ_API_KEY tanımlı değil! `.env` veya Streamlit Secrets'ı kontrol et.")


# --- ANA BAŞLIK ---
st.title("🎯 CV & İş İlanı Uyumluluk Analizörü")
st.markdown(
    "CV PDF'ini yükle, hedef iş ilanını yapıştır; **3 uzman yapay zeka ajanı** "
    "ATS uyumluluğunu ölçsün, CV maddelerini STAR formatında güçlendirsin ve "
    "**Zekai** için sesli mülakat paketi hazırlasın."
)

# --- GİRDİ ALANI (2 SÜTUN) ---
col_cv, col_job = st.columns(2, gap="large")

with col_cv:
    st.subheader("1. Aday CV'si")
    uploaded_pdf = st.file_uploader(
        "CV dosyanı PDF olarak yükle",
        type=["pdf"],
        help="Metin tabanlı (taranmamış) PDF dosyaları desteklenir.",
    )
    with st.expander("Veya CV metnini elle yapıştır (opsiyonel)"):
        manual_cv_text = st.text_area(
            "CV Metni",
            height=180,
            placeholder="PDF yerine metin yapıştırmak istersen buraya girebilirsin...",
            label_visibility="collapsed",
        )

with col_job:
    st.subheader("2. Hedef İş İlanı")
    job_description = st.text_area(
        "İş ilanı metnini buraya yapıştır",
        height=245,
        placeholder=(
            "LinkedIn, Kariyer.net veya şirket kariyer sayfasındaki iş ilanının "
            "gereksinimler ve sorumluluklar kısmını buraya yapıştır..."
        ),
    )

# --- ANALİZİ BAŞLAT BUTONU ---
run_clicked = st.button(
    "🚀 3 Ajanla Analizi Başlat",
    type="primary",
    use_container_width=True,
)

if run_clicked:
    # 1. CV metnini hazırla
    cv_text = ""
    if uploaded_pdf is not None:
        try:
            cv_text = extract_text_from_pdf(uploaded_pdf)
        except ValueError as err:
            st.error(f"PDF Hatası: {err}")
            st.stop()
    elif manual_cv_text.strip():
        cv_text = manual_cv_text.strip()

    # 2. Girdi doğrulama
    if len(cv_text) < 50:
        st.warning("Lütfen geçerli bir CV PDF'i yükle veya en az 50 karakterlik CV metni gir.")
        st.stop()

    if len(job_description.strip()) < 50:
        st.warning("Lütfen en az 50 karakterlik bir iş ilanı metni yapıştır.")
        st.stop()

    # 3. Orkestratörü canlı ilerleme çubuğuyla çalıştır
    progress_bar = st.progress(0, text="Ajanlar hazırlanıyor...")

    with st.status("Çoklu ajan analizi çalışıyor...", expanded=True) as status_box:
        def handle_progress(percent: int, message: str) -> None:
            progress_bar.progress(percent, text=message)
            st.write(f"**[{percent}%]** {message}")

        try:
            orchestrator = CVJobMatcherOrchestrator()
            result = orchestrator.run(
                cv_text=cv_text,
                job_description=job_description.strip(),
                language=language,
                on_progress=handle_progress,
            )
            status_box.update(
                label="Tüm ajanlar analizini tamamladı!",
                state="complete",
                expanded=False,
            )
            st.session_state.analysis_result = result
            st.session_state.analyzed_job_title = (
                job_title_input.strip() or "Hedef Pozisyon"
            )
        except Exception as exc:
            status_box.update(label="Analiz sırasında bir hata oluştu.", state="error")
            st.error(f"Hata detayı: {exc}")
            st.stop()


# --- SONUÇ EKRANI ---
result: FullAnalysisResult | None = st.session_state.analysis_result

if result is not None:
    st.divider()
    job_title = st.session_state.analyzed_job_title
    ats = result.ats_report
    rewrite = result.rewrite_report
    interview = result.interview_prep

    # Üst Özet Metrikleri
    st.subheader(f"📈 Analiz Özeti — {job_title}")
    status_label, delta_color = _score_status(ats.match_score)

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("ATS Uyum Skoru", f"{ats.match_score} / 100", status_label, delta_color=delta_color)
    m2.metric("Eşleşen Beceri", len(ats.matched_skills))
    m3.metric("Eksik Beceri", len(ats.missing_skills))
    m4.metric("Mülakat Sorusu", len(interview.questions))

    st.progress(ats.match_score / 100)

    # İndirme Butonları (Tam Rapor & Zekai Paketi)
    full_md = export_full_report_markdown(result, job_title=job_title)
    zekai_md = export_zekai_interview_pack(result, job_title=job_title)
    file_slug = _slugify(job_title)

    dl1, dl2 = st.columns(2)
    with dl1:
        st.download_button(
            label="📄 Tam Analiz Raporunu İndir (.md)",
            data=full_md,
            file_name=f"cv_analiz_raporu_{file_slug}.md",
            mime="text/markdown",
            use_container_width=True,
        )
    with dl2:
        st.download_button(
            label="🎙️ Zekai Mülakat Paketini İndir (.md)",
            data=zekai_md,
            file_name=f"zekai_mulakat_paketi_{file_slug}.md",
            mime="text/markdown",
            type="primary",
            use_container_width=True,
        )

    st.markdown("")

    # Sekmeli Detay Raporu
    tab_ats, tab_rewrite, tab_interview = st.tabs(
        [
            "📊 1. ATS Analizi",
            "✍️ 2. CV İyileştirme",
            "🎯 3. Teknik Mülakat & Zekai",
        ]
    )

    # --- SEKME 1: ATS ---
    with tab_ats:
        st.markdown("### Yönetici Özeti")
        st.info(ats.summary)

        s_col1, s_col2 = st.columns(2, gap="medium")
        with s_col1:
            st.markdown("### ✅ Güçlü Eşleşen Beceriler")
            _render_badges(
                ats.matched_skills,
                bg_color="#e6f4ea",
                border_color="#34a853",
                text_color="#137333",
            )
        with s_col2:
            st.markdown("### ⚠️ Eksik / Zayıf Beceriler")
            _render_badges(
                ats.missing_skills,
                bg_color="#fce8e6",
                border_color="#ea4335",
                text_color="#c5221f",
            )

        st.markdown("### 🚩 Dikkat Edilmesi Gerekenler (Red Flags)")
        if ats.red_flags:
            for flag in ats.red_flags:
                st.warning(flag)
        else:
            st.success("Kritik bir red flag tespit edilmedi!")

    # --- SEKME 2: CV REWRITER ---
    with tab_rewrite:
        st.markdown("### Önerilen 'Hakkımda / Summary' Paragrafı")
        st.success(rewrite.suggested_summary)

        st.markdown("### STAR Formatında Güçlendirilmiş CV Maddeleri")
        for idx, bullet in enumerate(rewrite.rewritten_bullets, start=1):
            with st.container(border=True):
                st.markdown(f"**İyileştirme #{idx}**")
                c_old, c_new = st.columns(2, gap="medium")
                with c_old:
                    st.caption("Mevcut İfade")
                    st.markdown(f"> {bullet.original}")
                with c_new:
                    st.caption("✨ STAR Formatında Güçlendirilmiş")
                    st.markdown(f"**{bullet.improved}**")
                st.caption(f"💡 **Neden daha güçlü?** {bullet.reason}")

    # --- SEKME 3: INTERVIEW PREP & ZEKAI ---
    with tab_interview:
        st.markdown("### 📚 Mülakata Kadar Öncelikli Çalışma Konuları")
        for priority in interview.study_priorities:
            st.markdown(f"- {priority}")

        st.divider()
        st.markdown("### 🧠 İlana & Eksiklerine Özel 5 Teknik Soru")

        diff_emoji = {"Kolay": "🟢", "Orta": "🟡", "Zor": "🔴"}

        for idx, q in enumerate(interview.questions, start=1):
            badge = diff_emoji.get(q.difficulty, "⚪")
            with st.container(border=True):
                st.markdown(
                    f"**Soru {idx}** · `{q.focus_area}` · {badge} **{q.difficulty}**"
                )
                st.markdown(f"#### {q.question}")
                with st.expander("Beklenen Kilit Noktaları Gör (Önce kendin cevapla!)"):
                    for point in q.key_points_to_mention:
                        st.markdown(f"- {point}")