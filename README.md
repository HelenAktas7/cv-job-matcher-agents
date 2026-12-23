# 🎯 CV & Job Matcher Agents

[![Python 3.11+](https://img.shields.io/badge/Python-3.11%2B-blue.svg)](https://www.python.org/)
[![Groq API](https://img.shields.io/badge/LLM-Groq%20API-orange.svg)](https://console.groq.com/)
[![Pydantic v2](https://img.shields.io/badge/Validation-Pydantic%20v2-E92063.svg)](https://docs.pydantic.dev/)
[![Streamlit](https://img.shields.io/badge/UI-Streamlit-FF4B4B.svg)](https://streamlit.io/)

> **Canlı Demo:** _Streamlit Cloud deploy sonrası buraya canlı URL eklenecek_

CV PDF'ini hedef iş ilanıyla kıyaslayan, **3 uzman yapay zeka ajanından** oluşan çoklu ajan (multi-agent) kariyer asistanı.  
Sadece puan vermez; ATS eksiklerini tespit eder, CV maddelerini **STAR formatında** güçlendirir ve sesli mülakat pratiği için **Zekai Mülakat Paketi (`.md`)** üretir.

---

## 🏗️ Çoklu Ajan Mimarisi (Multi-Agent Pipeline)

Ajanlar birbirinden bağımsız değil, **zincirleme (handoff)** çalışır: Ajan 2 ve Ajan 3, doğrudan Ajan 1'in (`ATSAnalyzerAgent`) tespit ettiği eksik becerileri ve riskleri (`red_flags`) girdi olarak kullanır.

```mermaid
flowchart TD
    A["CV PDF + İş İlanı"] --> B["pypdf Metin Çıkarıcı"]
    B --> C["Ajan 1: ATSAnalyzerAgent"]
    C -->|"ATSReport (Skor, Eksikler, Red Flags)"| D["Ajan 2: ResumeRewriterAgent"]
    C -->|"ATSReport (Skor, Eksikler, Red Flags)"| E["Ajan 3: InterviewPrepAgent"]
    D -->|"RewriteReport (STAR Maddeleri + Summary)"| F["FullAnalysisResult"]
    E -->|"InterviewPrepReport (5 Soru + Rubrik)"| F
    F --> G["Streamlit Dashboard"]
    F --> H["Tam Analiz Raporu (.md)"]
    F --> I["Zekai Sesli Mülakat Paketi (.md)"]
```

### Öne Çıkan Mühendislik Özellikleri
- **Katı Yapısal Çıktı (Pydantic v2):** Her ajan çıktısı `ATSReport`, `RewriteReport` ve `InterviewPrepReport` şemalarıyla doğrulanır.
- **Self-Healing Retry Motoru (`src/llm_client.py`):** LLM bozuk veya eksik JSON döndürürse Pydantic `ValidationError` mesajı modele geri beslenerek çıktı otomatik onarılır.
- **Halüsinasyon Önleme:** `ResumeRewriterAgent`, CV'de olmayan sahte deneyim/metrik uydurmaz; eksik sayısal veriler için `[%X]` gibi doldurulabilir yer tutucular kullanır.
- **Zekai Köprüsü (Agent-to-Agent Context Packaging):** `src/exporter.py`, sesli mülakat asistanı **Zekai**'ye doğrudan yüklenebilen yönergeli + rubrikli mülakat paketi üretir.
- **Arayüzden Bağımsız Orkestratör:** `on_progress` callback deseni sayesinde iş akışı Streamlit'ten tamamen izoledir.

---

## 🛠️ Teknoloji Yığını

| Katman | Teknoloji | Kullanım Amacı |
| :--- | :--- | :--- |
| **Dil** | Python 3.11+ | Tip güvenliği ve modern AI ekosistemi |
| **LLM Motoru** | Groq API (`openai/gpt-oss-120b`) | Düşük gecikmeli çıkarım ve güçlü JSON üretimi |
| **Yapısal Doğrulama** | Pydantic v2 | Şema zorlama ve otomatik hata geri bildirimi |
| **PDF Ayrıştırma** | `pypdf` | Saf Python — Windows & Linux'ta derlemesiz çalışır |
| **Web Arayüzü** | Streamlit | Canlı ilerleme çubuğu, skor kartları, sekmeli rapor |
| **Konfigürasyon** | `python-dotenv` + `st.secrets` | Yerel `.env` ve Streamlit Cloud çift ortam desteği |

---

## 📁 Proje Yapısı

```text
cv-job-matcher-agents/
├── app.py                     # Streamlit web arayüzü
├── requirements.txt           # Python bağımlılıkları
├── .env.example               # Ortam değişkeni şablonu
├── .gitignore                 # Gizli anahtar ve sanal ortam koruması
└── src/
    ├── config.py              # .env ve Streamlit Secrets ayar yöneticisi
    ├── schemas.py             # Pydantic v2 veri modelleri
    ├── pdf_parser.py          # PDF metin çıkarıcı ve temizleyici
    ├── llm_client.py          # Groq istemcisi + self-healing retry motoru
    ├── orchestrator.py        # 3 ajanı koordine eden pipeline yöneticisi
    ├── exporter.py            # Tam Rapor (.md) & Zekai Mülakat Paketi (.md)
    └── agents/
        ├── ats_analyzer.py    # Ajan 1: ATS uyumluluk ve skill gap analizi
        ├── resume_rewriter.py # Ajan 2: STAR formatında CV iyileştirici
        └── interview_prep.py  # Ajan 3: 5 teknik soru ve çalışma planı
```

---

## 🚀 Yerel Kurulum ve Çalıştırma

```bash
# 1. Repoyu klonla
git clone https://github.com/HelenAktas7/cv-job-matcher-agents.git
cd cv-job-matcher-agents

# 2. Sanal ortam oluştur ve aktif et (Windows PowerShell)
python -m venv venv
.\venv\Scripts\Activate.ps1

# 3. Bağımlılıkları kur
pip install -r requirements.txt

# 4. Ortam değişkenlerini ayarla
copy .env.example .env
# .env dosyasını açıp kendi GROQ_API_KEY anahtarını yaz

# 5. Uygulamayı başlat
streamlit run app.py
```

---

## ☁️ Streamlit Cloud Deploy

1. Repoyu GitHub'a yükle.
2. [Streamlit Community Cloud](https://share.streamlit.io/) üzerinden **Create app** diyerek bu repoyu ve `app.py` dosyasını seç.
3. **Advanced settings → Secrets** bölümüne şu değişkenleri ekle:

```toml
GROQ_API_KEY = "gsk_senin_groq_api_anahtarin"
GROQ_MODEL = "openai/gpt-oss-120b"
```

4. **Deploy** butonuna bas — birkaç dakika içinde canlıya çıkacaktır.