import os
from dataclasses import dataclass
from dotenv import load_dotenv

# Proje kökündeki .env dosyasını yükler (varsa)
load_dotenv()


def _get_setting(key: str, default: str = "") -> str:
    """
    Ayarları önce yerel ortam değişkenlerinden (.env),
    bulamazsa Streamlit Cloud Secrets'tan okur.
    """
    value = os.getenv(key)
    if value:
        return value.strip()

    try:
        import streamlit as st
        if key in st.secrets:
            return str(st.secrets[key]).strip()
    except Exception:
        # Streamlit çalışmıyorken veya secrets.toml yokken hata fırlatmasın
        pass

    return default


@dataclass(frozen=True)
class Settings:
    groq_api_key: str = _get_setting("GROQ_API_KEY")
    groq_model: str = _get_setting("GROQ_MODEL", "openai/gpt-oss-120b")
    temperature: float = 0.2
    max_retries: int = 2

    def validate(self) -> None:
        """Uygulama başlamadan zorunlu ayarların dolu olduğunu doğrular."""
        if not self.groq_api_key:
            raise ValueError(
                "GROQ_API_KEY bulunamadı! Yerelde .env dosyasına, "
                "Streamlit Cloud'da ise App Secrets bölümüne ekleyin."
            )


settings = Settings()