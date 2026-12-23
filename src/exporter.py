from datetime import datetime

from src.schemas import FullAnalysisResult


def _bullet_list(items: list[str], empty_text: str = "Belirtilmedi") -> str:
    """Listeyi temiz Markdown madde işaretlerine dönüştürür."""
    if not items:
        return f"- {empty_text}"
    return "\n".join(f"- {item}" for item in items)


def export_full_report_markdown(
    result: FullAnalysisResult,
    job_title: str = "Hedef Pozisyon",
) -> str:
    """Tüm 3 ajanın çıktısını tek bir kapsamlı Markdown raporuna dönüştürür."""
    ats = result.ats_report
    rewrite = result.rewrite_report
    interview = result.interview_prep
    date_str = datetime.now().strftime("%d.%m.%Y %H:%M")

    lines: list[str] = [
        f"# CV & İş İlanı Uyumluluk Raporu — {job_title}",
        f"> **Oluşturulma Tarihi:** {date_str} | **ATS Uyum Skoru:** `{ats.match_score}/100`",
        "",
        "---",
        "",
        "## 1. ATS Uyumluluk Analizi",
        "",
        "### Yönetici Özeti",
        ats.summary,
        "",
        "### Güçlü Eşleşen Beceriler",
        _bullet_list(ats.matched_skills),
        "",
        "### Eksik / Güçlendirilmesi Gereken Beceriler",
        _bullet_list(ats.missing_skills),
        "",
        "### Dikkat Edilmesi Gerekenler (Red Flags)",
        _bullet_list(ats.red_flags, empty_text="Kritik bir risk tespit edilmedi."),
        "",
        "---",
        "",
        "## 2. CV İyileştirme Önerileri",
        "",
        "### Önerilen 'Hakkımda / Summary' Paragrafı",
        f"> {rewrite.suggested_summary}",
        "",
        "### STAR Formatında Güçlendirilmiş CV Maddeleri",
    ]

    for idx, bullet in enumerate(rewrite.rewritten_bullets, start=1):
        lines.extend(
            [
                f"#### Madde {idx}",
                f"- **Mevcut:** {bullet.original}",
                f"- **İyileştirilmiş:** {bullet.improved}",
                f"- **Neden Daha Güçlü?** {bullet.reason}",
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## 3. Teknik Mülakat Hazırlığı",
            "",
            "### Mülakat Soruları",
        ]
    )

    for idx, q in enumerate(interview.questions, start=1):
        lines.extend(
            [
                f"#### Soru {idx} ({q.difficulty} — {q.focus_area})",
                f"**Soru:** {q.question}",
                "",
                "**Cevapta Değinilmesi Gereken Kilit Noktalar:**",
                _bullet_list(q.key_points_to_mention),
                "",
            ]
        )

    lines.extend(
        [
            "### Mülakata Kadar Öncelikli Çalışma Konuları",
            _bullet_list(interview.study_priorities),
            "",
        ]
    )

    return "\n".join(lines)


def export_zekai_interview_pack(
    result: FullAnalysisResult,
    job_title: str = "Hedef Pozisyon",
) -> str:
    """
    Zekai sesli/yazılı mülakat asistanına yüklenmek üzere özel yapılandırılmış
    mülakat oturumu paketi (.md) üretir.
    """
    ats = result.ats_report
    interview = result.interview_prep
    date_str = datetime.now().strftime("%d.%m.%Y")

    lines: list[str] = [
        f"# ZEKAI MÜLAKAT PAKETİ — {job_title}",
        f"Tarih: {date_str} | ATS Ön Değerlendirme Skoru: {ats.match_score}/100",
        "",
        "## MÜLAKATÇI (ZEKAI) TALİMATLARI",
        (
            "Bu belge, adayla gerçekçi bir teknik mülakat simülasyonu yapmak için hazırlanmıştır. "
            "Mülakatı yürütürken şu kurallara uy:"
        ),
        "1. Aşağıdaki soruları **tek tek** sor; bir sorunun cevabını almadan sıradaki soruya geçme.",
        "2. Adayın cevabını, her sorunun altındaki **Değerlendirme Rubriği (Beklenen Kilit Noktalar)** ile karşılaştır.",
        "3. Cevap yüzeysel kalırsa veya kritik bir nokta eksikse, sıradaki soruya geçmeden önce **1 kısa takip (follow-up) sorusu** sor.",
        "4. Tüm sorular bittiğinde adaya güçlü yönlerini, eksik kalan teknik noktaları ve **10 üzerinden genel mülakat puanını** özetle.",
        "",
        "---",
        "",
        "## ADAY PROFİL ÖZETİ & SORGULANACAK BOŞLUKLAR",
        f"- **Genel Özet:** {ats.summary}",
        f"- **Güçlü Olduğu Alanlar:** {', '.join(ats.matched_skills) or 'Belirtilmedi'}",
        f"- **Eksik Beceriler (Özellikle Yokla):** {', '.join(ats.missing_skills) or 'Yok'}",
        f"- **Dikkat Edilmesi Gerekenler (Red Flags):** {', '.join(ats.red_flags) or 'Yok'}",
        "",
        "---",
        "",
        "## TEKNİK MÜLAKAT SORULARI VE DEĞERLENDİRME RUBRİĞİ",
    ]

    for idx, q in enumerate(interview.questions, start=1):
        lines.extend(
            [
                f"### Soru {idx} | Odak: {q.focus_area} | Zorluk: {q.difficulty}",
                f"**Adaya Sorulacak Soru:** {q.question}",
                "",
                "**Değerlendirme Rubriği (Adayın Cevabında Aranan Kilit Noktalar):**",
                _bullet_list(q.key_points_to_mention),
                "",
            ]
        )

    lines.extend(
        [
            "---",
            "",
            "## MÜLAKAT SONU ÖNERİLECEK ÇALIŞMA ÖNCELİKLERİ",
            _bullet_list(interview.study_priorities),
            "",
        ]
    )

    return "\n".join(lines)