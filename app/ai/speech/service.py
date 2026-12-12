"""Speech intelligence service using Groq Whisper large-v3 and dynamic Groq LLM translation."""

from utils.groq_client import chat_completion, get_groq_client


class SpeechService:
    """Transcribes and normalizes multilingual audio into clean English text."""

    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.wav"):
        client = get_groq_client()
        if client is None:
            return {
                "status": "error",
                "error": "Groq API Key is missing. Please configure it in the 'API Keys' page.",
            }

        try:
            transcription = client.audio.transcriptions.create(
                file=(filename or "audio.wav", audio_bytes),
                model="whisper-large-v3",
            )
            raw_text = transcription.text.strip()

            final_text = raw_text
            model_used = "whisper-large-v3"
            if raw_text:
                try:
                    translated, chat_model = chat_completion(
                        system_prompt=(
                            "You are a highly accurate translator. The user will provide a raw audio "
                            "transcription that may contain romanized text of other languages (like Hindi, "
                            "Telugu, etc.), mixed languages, or transcription noise. Translate ALL of it into "
                            "pure, coherent English. Only output the final translated text."
                        ),
                        user_prompt=raw_text,
                        temperature=0.2,
                        max_tokens=1024,
                    )
                    if translated:
                        final_text = translated
                        model_used = f"whisper-large-v3 + {chat_model}"
                except Exception:
                    # Keep raw Whisper transcript if translation step hits rate limit
                    pass

            return {
                "status": "success",
                "model": model_used,
                "raw_text": raw_text,
                "transcription": final_text,
            }
        except Exception as exc:
            return {"status": "error", "error": str(exc)}
