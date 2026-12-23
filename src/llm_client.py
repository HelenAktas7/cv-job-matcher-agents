import json
import re
from typing import Type, TypeVar

from groq import Groq
from pydantic import BaseModel, ValidationError

from src.config import settings

# Herhangi bir Pydantic modelini (ATSReport, RewriteReport vb.) temsil eden jenerik tip
T = TypeVar("T", bound=BaseModel)


class GroqStructuredClient:
    """
    Groq API'den katı Pydantic şemalarına uygun JSON çıktısı alan
    ve şema hatasında kendini otomatik düzelten (self-healing) istemci.
    """

    def __init__(
        self,
        api_key: str | None = None,
        model: str | None = None,
        temperature: float | None = None,
        max_retries: int | None = None,
    ) -> None:
        if api_key is None:
            settings.validate()

        self.api_key = api_key or settings.groq_api_key
        self.model = model or settings.groq_model
        self.temperature = (
            settings.temperature if temperature is None else temperature
        )
        self.max_retries = (
            settings.max_retries if max_retries is None else max_retries
        )
        self.client = Groq(api_key=self.api_key)

    @staticmethod
    def _clean_json_text(raw_text: str) -> str:
        """Model JSON'u ```json ... ``` bloğu içine sardıysa temizler."""
        cleaned = raw_text.strip()
        cleaned = re.sub(r"^```(?:json)?\s*", "", cleaned)
        cleaned = re.sub(r"\s*```$", "", cleaned)
        return cleaned.strip()

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        response_model: Type[T],
    ) -> T:
        """
        LLM'e şema kurallarını verir, JSON çıktısını Pydantic ile doğrular.
        Doğrulama başarısız olursa hata mesajını modele geri gönderip tekrar dener.
        """
        schema_json = json.dumps(
            response_model.model_json_schema(),
            ensure_ascii=False,
            indent=2,
        )

        full_system_prompt = (
            f"{system_prompt}\n\n"
            "KRİTİK ÇIKTI KURALI:\n"
            "Yanıtını SADECE geçerli bir JSON nesnesi olarak döndür. "
            "JSON dışında hiçbir açıklama, selamlama veya markdown metni yazma.\n"
            "Üreteceğin JSON aşağıdaki JSON Schema ile birebir uyumlu olmalıdır:\n"
            f"{schema_json}"
        )

        messages: list[dict[str, str]] = [
            {"role": "system", "content": full_system_prompt},
            {"role": "user", "content": user_prompt},
        ]

        last_error: Exception | None = None

        for attempt in range(1, self.max_retries + 2):
            response = self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=self.temperature,
                max_completion_tokens=4096,
                response_format={"type": "json_object"},
            )

            raw_content = response.choices[0].message.content or ""
            cleaned_json = self._clean_json_text(raw_content)

            try:
                return response_model.model_validate_json(cleaned_json)
            except (ValidationError, json.JSONDecodeError) as exc:
                last_error = exc
                if attempt <= self.max_retries:
                    # Hatalı çıktıyı ve Pydantic hatasını modele geri verip düzeltmesini istiyoruz
                    messages.append({"role": "assistant", "content": raw_content})
                    messages.append(
                        {
                            "role": "user",
                            "content": (
                                "Ürettiğin JSON şema doğrulamasından geçemedi. "
                                f"Hata detayı:\n{exc}\n\n"
                                "Lütfen hataları düzeltip SADECE geçerli JSON döndür."
                            ),
                        }
                    )

        raise RuntimeError(
            f"LLM {self.max_retries + 1} denemede geçerli "
            f"{response_model.__name__} JSON'u üretemedi. Son hata: {last_error}"
        )