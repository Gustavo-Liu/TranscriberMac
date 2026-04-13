"""Optional LLM refinement of transcription text via OpenAI GPT."""

from openai import OpenAI

from config import RefinementConfig


class LLMRefiner:
    def __init__(self, api_key: str, refinement_config: RefinementConfig):
        self._client = OpenAI(api_key=api_key)
        self._config = refinement_config

    def refine(self, raw_text: str) -> str:
        """Refine raw transcription text. Returns original on failure or if disabled."""
        if not self._config.enabled:
            return raw_text

        try:
            response = self._client.chat.completions.create(
                model=self._config.model,
                messages=[
                    {"role": "system", "content": self._config.system_prompt},
                    {"role": "user", "content": raw_text},
                ],
                temperature=0.3,
                timeout=30.0,
            )
            refined = response.choices[0].message.content
            return refined.strip() if refined else raw_text
        except Exception as e:
            print(f"LLM refinement failed (using raw text): {e}")
            return raw_text

    def update_client(self, api_key: str) -> None:
        """Recreate OpenAI client with a new API key."""
        self._client = OpenAI(api_key=api_key)
