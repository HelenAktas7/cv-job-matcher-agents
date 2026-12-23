from typing import Literal
from pydantic import BaseModel, Field


# --- AJAN 1: ATSAnalyzerAgent Çıktısı ---
class ATSReport(BaseModel):
    match_score: int = Field(
        ...,
        ge=0,
        le=100,
        description="CV ile iş ilanı arasındaki genel uyumluluk puanı (0-100).",
    )
    summary: str = Field(
        ...,
        min_length=10,
        description="Adayın ilana uygunluğunu özetleyen 2-3 cümlelik yönetici özeti.",
    )
    matched_skills: list[str] = Field(
        default_factory=list,
        description="CV'de zaten güçlü şekilde bulunan ve ilanla örtüşen teknik beceriler.",
    )
    missing_skills: list[str] = Field(
        default_factory=list,
        description="İlanda istenen ancak CV'de eksik veya zayıf kalan anahtar kelimeler.",
    )
    red_flags: list[str] = Field(
        default_factory=list,
        description="İşe alımcının dikkatini çekebilecek boşluklar, riskler veya netleştirilmesi gereken noktalar.",
    )


# --- AJAN 2: ResumeRewriterAgent Çıktısı ---
class BulletRewrite(BaseModel):
    original: str = Field(
        ...,
        description="CV'de mevcut olan zayıf veya genel ifade (yoksa iyileştirilmesi önerilen alan).",
    )
    improved: str = Field(
        ...,
        description="STAR formatında, somut etki/metrik içeren güçlendirilmiş CV maddesi.",
    )
    reason: str = Field(
        ...,
        description="Bu değişikliğin ATS ve işe alımcı açısından neden daha etkili olduğu.",
    )


class RewriteReport(BaseModel):
    rewritten_bullets: list[BulletRewrite] = Field(
        ...,
        min_length=1,
        description="İlana göre iyileştirilmiş 3-5 adet somut CV maddesi.",
    )
    suggested_summary: str = Field(
        ...,
        min_length=20,
        description="Bu ilana özel yazılmış 3 cümlelik güçlü CV 'Hakkımda / Summary' paragrafı.",
    )


# --- AJAN 3: InterviewPrepAgent Çıktısı ---
class InterviewQuestion(BaseModel):
    question: str = Field(
        ...,
        description="İlana ve adayın CV'sindeki eksikliklere özel teknik mülakat sorusu.",
    )
    focus_area: str = Field(
        ...,
        description="Sorunun ölçtüğü ana konu/beceri (örn. RAG, FastAPI, System Design).",
    )
    difficulty: Literal["Kolay", "Orta", "Zor"] = Field(
        ...,
        description="Sorunun zorluk seviyesi: yalnızca 'Kolay', 'Orta' veya 'Zor'.",
    )
    key_points_to_mention: list[str] = Field(
        ...,
        min_length=1,
        description="Adayın güçlü bir cevap verirken mutlaka değinmesi gereken 2-4 kilit nokta.",
    )


class InterviewPrepReport(BaseModel):
    questions: list[InterviewQuestion] = Field(
        ...,
        min_length=1,
        description="İlana ve eksikliklere özel hazırlanmış 5 adet teknik mülakat sorusu.",
    )
    study_priorities: list[str] = Field(
        ...,
        min_length=1,
        description="Mülakata kadar öncelikli tekrar edilmesi gereken 3-5 konu.",
    )


# --- TÜM SÜRECİN BİRLEŞİK ÇIKTISI ---
class FullAnalysisResult(BaseModel):
    ats_report: ATSReport
    rewrite_report: RewriteReport
    interview_prep: InterviewPrepReport