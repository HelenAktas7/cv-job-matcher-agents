from src.llm_client import GroqStructuredClient
from src.schemas import ATSReport


SYSTEM_PROMPT = """Sen kıdemli bir Teknik İşe Alımcı (Senior Technical Recruiter) ve ATS (Applicant Tracking System) uzmanısın.
Görevin, verilen aday CV'si ile iş ilanını nesnel, gerçekçi ve analitik biçimde kıyaslamaktır.

Kurallar:
- Puanlamada (0-100) dürüst ve gerçekçi ol; eksik kritik beceriler varsa puanı şişirme.
- Sadece CV metninde gerçekten geçen yetkinlikleri `matched_skills` içine yaz; varsayım yapma.
- İlanda açıkça istenen ama CV'de olmayan veya çok yüzeysel kalan becerileri `missing_skills` içine yaz.
- `red_flags` alanında işe alımcının mülakatta sorgulayacağı somut boşlukları, rol seviyesi uyumsuzluklarını veya belirsiz ifadeleri belirt.
- Tüm metin alanlarını istenen dilde, net ve profesyonel bir üslupla yaz.
"""


class ATSAnalyzerAgent:
    """CV ile iş ilanı arasındaki ATS uyumluluğunu analiz eden Ajan 1."""

    def __init__(self, llm_client: GroqStructuredClient) -> None:
        self.llm = llm_client

    def run(
        self,
        cv_text: str,
        job_description: str,
        language: str = "Türkçe",
    ) -> ATSReport:
        user_prompt = (
            f"Çıktı dili: {language}\n\n"
            f"=== ADAY CV'Sİ ===\n{cv_text}\n\n"
            f"=== İŞ İLANI ===\n{job_description}\n\n"
            "Yukarıdaki CV'yi iş ilanına göre ATS ve teknik işe alım kriterleriyle değerlendir."
        )
        return self.llm.generate_structured(
            system_prompt=SYSTEM_PROMPT,
            user_prompt=user_prompt,
            response_model=ATSReport,
        )