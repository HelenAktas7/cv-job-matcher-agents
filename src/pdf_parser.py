import re
from pathlib import Path
from typing import BinaryIO
from pypdf import PdfReader


def _clean_text(raw_text: str) -> str:
    """PDF'ten çıkan dağınık boşluk ve satır sonlarını temizler."""
    # Windows/Mac satır sonlarını normalize et
    text = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    # Her satırın başındaki/sonundaki gereksiz boşlukları temizle
    lines = [re.sub(r"[ \t]+", " ", line).strip() for line in text.split("\n")]
    # 3 ve üzeri ardışık boş satırı tek boş satıra indir
    cleaned = "\n".join(lines)
    cleaned = re.sub(r"\n{3,}", "\n\n", cleaned)
    return cleaned.strip()


def extract_text_from_pdf(source: str | Path | BinaryIO) -> str:
    """
    Bir PDF dosya yolundan (str/Path) veya Streamlit'in yüklediği
    bellek akışından (UploadedFile / BinaryIO) temiz metin çıkarır.
    """
    try:
        reader = PdfReader(source)
    except Exception as exc:
        raise ValueError(f"PDF dosyası okunamadı: {exc}") from exc

    if reader.is_encrypted:
        raise ValueError(
            "PDF dosyası şifreli. Lütfen şifresiz bir CV PDF'i yükleyin."
        )

    pages_text: list[str] = []
    for page in reader.pages:
        page_content = page.extract_text() or ""
        if page_content.strip():
            pages_text.append(page_content)

    full_text = _clean_text("\n\n".join(pages_text))

    if len(full_text) < 50:
        raise ValueError(
            "PDF içinden yeterli metin çıkarılamadı. "
            "Dosya taranmış bir görsel (resim tabanlı PDF) olabilir."
        )

    return full_text