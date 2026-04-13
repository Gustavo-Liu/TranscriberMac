"""OpenAI Whisper API transcription client."""

from openai import OpenAI

from config import WhisperConfig


class WhisperTranscriber:
    def __init__(self, api_key: str, whisper_config: WhisperConfig):
        self._client = OpenAI(api_key=api_key)
        self._config = whisper_config

    def transcribe(self, audio_path: str) -> str:
        """Transcribe audio file using Whisper API, returns text."""
        with open(audio_path, "rb") as audio_file:
            kwargs = {
                "model": self._config.model,
                "file": audio_file,
                "response_format": "text",
            }
            if self._config.language:
                kwargs["language"] = self._config.language

            result = self._client.audio.transcriptions.create(**kwargs, timeout=60.0)

        # response_format="text" returns a plain string
        if isinstance(result, str):
            return result.strip()
        return str(result).strip()

    def update_client(self, api_key: str) -> None:
        """Recreate OpenAI client with a new API key."""
        self._client = OpenAI(api_key=api_key)
