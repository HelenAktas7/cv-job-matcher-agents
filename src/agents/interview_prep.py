from src.llm_client import GroqStructuredClient
from src.schemas import ATSReport, InterviewPrepReport


SYSTEM_PROMPT = """Sen kıdemli bir Teknik Mülakatçı (Staff Engineer / Hiring Manager) olarak görev yapıyorsun.
Görevin, adayın CV'si, hedef iş ilanı ve ATS raporundaki eksik/riskli alanlara özel teknik mülakat hazırlık paketi üretmektir.

Kurallar:
- `questions` alanında tam olarak 5 adet ilana ve adayın profiline özel teknik mülakat sorusu hazırla.
- Soruların bir kısmı adayın güçlü yönlerini derinlemesine ölçmeli, bir kısmı ise `missing_skills` ve `red_flags` alanlarındaki boşlukları doğrudan test etmelidir.
- Zorluk seviyelerini dengeli dağıt ve `difficulty` alanında KESİNLİKLE yalnızca 'Kolay', 'Orta' veya 'Zor' değerlerinden birini kullan.
- Her soru için `key_points_to_mention` alanına adayın mülakatta mutlaka değinmesi gereken 2-4 somut teknik kilit nokta yaz.
- `study_priorities` alanına mülakata kadar öncelikli tekrar edilmesi gereken 3-5 somut konu başlığı yaz.
- Tüm metin alanlarını istenen dilde yaz.
"""


class InterviewPrepAgent:
    """İlana ve CV eksikliklerine özel teknik mülakat soruları üreten Ajan 3."""

    def __init__(self, llm_client: GroqStructuredClient) -> None:
        self.llm = llm_client

    def run(
        self,
        cv_text: str,
        job_description: str,
        ats_report: ATSReport,
        language: str = "Türkçe",
    ) -> InterviewPrepReport:
        user_prompt = (
            f"Çıktı dili: {language}\n\n"
            f"=== ADAY CV'Sİ ===\n{cv_text}\n\n"
            f"=== İŞ İLANI ===\n{job_description}\n\n"
            "=== AJAN 1 (ATS) ANALİZ ÖZETİ ===\n"
            f"- Uyum Skoru: {ats_report.match_score}/100\n"
            f"- Eşleşen Beceriler: {', '.join(ats_report.matched_skills) or 'Yok'}\n"
            f"- Eksik Beceriler: {', '.join(ats_report.missing_skills) or 'Yok'}\n"
            f"- Red Flags: {', '.join(ats_report.red_flags) or 'Yok'}\n\n"
            "Bu adaya mülakatta sorulabilecek en isabetli 5 teknik soruyu ve çalışma önceliklerini hazırla."
        )
        return self.llm.generate_structured(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=InterviewPrepReport,
        )