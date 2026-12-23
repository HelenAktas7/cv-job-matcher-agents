from src.llm_client import GroqStructuredClient
from src.schemas import ATSReport, RewriteReport


SYSTEM_PROMPT = """Sen uzman bir Teknik Kariyer Koçu ve CV Editörüsün.
Görevin, adayın mevcut CV'sini hedef iş ilanına ve ATS analizinde tespit edilen eksikliklere göre güçlendirmektir.

Kurallar:
- `rewritten_bullets` içinde 3 ila 5 adet yüksek etkili madde iyileştirmesi sun.
- Her iyileştirmeyi STAR (Durum/Görev, Aksiyon, Sonuç) yaklaşımıyla, aksiyon fiilleriyle ve ölçülebilir etkiyle yaz.
- ASLA CV'de olmayan sahte deneyim, şirket veya teknoloji uydurma! Eğer CV'de somut sayısal metrik yoksa `[%X]` veya `[N]` gibi adayın sonradan doldurabileceği yer tutucular kullan.
- `suggested_summary` alanında bu ilana özel, ATS anahtar kelimelerini doğal biçimde içeren 3 cümlelik güçlü bir 'Hakkımda / Summary' paragrafı yaz.
- Tüm metin alanlarını istenen dilde yaz.
"""


class ResumeRewriterAgent:
    """ATS bulgularını kullanarak CV maddelerini ve özeti güçlendiren Ajan 2."""

    def __init__(self, llm_client: GroqStructuredClient) -> None:
        self.llm = llm_client

    def run(
        self,
        cv_text: str,
        job_description: str,
        ats_report: ATSReport,
        language: str = "Türkçe",
    ) -> RewriteReport:
        user_prompt = (
            f"Çıktı dili: {language}\n\n"
            f"=== ADAY CV'Sİ ===\n{cv_text}\n\n"
            f"=== İŞ İLANI ===\n{job_description}\n\n"
            "=== AJAN 1 (ATS) ANALİZ ÖZETİ ===\n"
            f"- Uyum Skoru: {ats_report.match_score}/100\n"
            f"- Eşleşen Beceriler: {', '.join(ats_report.matched_skills) or 'Yok'}\n"
            f"- Eksik Beceriler: {', '.join(ats_report.missing_skills) or 'Yok'}\n"
            f"- Dikkat Edilmesi Gerekenler: {', '.join(ats_report.red_flags) or 'Yok'}\n\n"
            "Bu bulgulara dayanarak CV'yi bu iş ilanı için en etkili hale getir."
        )
        return self.llm.generate_structured(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=RewriteReport,
        )