from collections.abc import Callable

from src.agents.ats_analyzer import ATSAnalyzerAgent
from src.agents.interview_prep import InterviewPrepAgent
from src.agents.resume_rewriter import ResumeRewriterAgent
from src.llm_client import GroqStructuredClient
from src.schemas import FullAnalysisResult

# Arayüz (Streamlit veya CLI) ilerleme çubuğunu güncelleyebilsin diye callback tipi
ProgressCallback = Callable[[int, str], None]


class CVJobMatcherOrchestrator:
    """3 uzman ajanı sırayla koordine eden ana iş akışı (pipeline) yöneticisi."""

    def __init__(self, llm_client: GroqStructuredClient | None = None) -> None:
        self.llm = llm_client or GroqStructuredClient()
        self.ats_agent = ATSAnalyzerAgent(self.llm)
        self.rewriter_agent = ResumeRewriterAgent(self.llm)
        self.interview_agent = InterviewPrepAgent(self.llm)

    def run(
        self,
        cv_text: str,
        job_description: str,
        language: str = "Türkçe",
        on_progress: ProgressCallback | None = None,
    ) -> FullAnalysisResult:
        def _notify(percent: int, message: str) -> None:
            if on_progress:
                on_progress(percent, message)

        _notify(10, "Ajan 1/3 (ATS Analyzer): CV ve iş ilanı eşleştiriliyor...")
        ats_report = self.ats_agent.run(
            cv_text=cv_text,
            job_description=job_description,
            language=language,
        )

        _notify(45, "Ajan 2/3 (Resume Rewriter): CV maddeleri STAR formatında güçlendiriliyor...")
        rewrite_report = self.rewriter_agent.run(
            cv_text=cv_text,
            job_description=job_description,
            ats_report=ats_report,
            language=language,
        )

        _notify(75, "Ajan 3/3 (Interview Prep): Eksiklere özel teknik mülakat soruları hazırlanıyor...")
        interview_prep = self.interview_agent.run(
            cv_text=cv_text,
            job_description=job_description,
            ats_report=ats_report,
            language=language,
        )

        _notify(100, "Tüm ajanlar analizini tamamladı!")

        return FullAnalysisResult(
            ats_report=ats_report,
            rewrite_report=rewrite_report,
            interview_prep=interview_prep,
        )