"""Speech intelligence service using Groq Whisper large-v3 and Llama 3 translation."""

from groq import Groq

from utils.config_loader import get_setting


class SpeechService:
    """Transcribes and normalizes multilingual audio into clean English text."""

    async def transcribe_audio(self, audio_bytes: bytes, filename: str = "audio.wav"):
        api_key = get_setting("GROQ_API_KEY")
        if not api_key:
            return {
                "status": "error",
                "error": "Groq API Key is missing. Please configure it in the '🔑 API Keys' page.",
            }

        try:
            client = Groq(api_key=api_key)
            transcription = client.audio.transcriptions.create(
                file=(filename or "audio.wav", audio_bytes),
                model="whisper-large-v3",
            )
            raw_text = transcription.text.strip()

            chat_completion = client.chat.completions.create(
                messages=[
                    {
                        "role": "system",
                        "content": (
                            "You are a highly accurate translator. The user will provide a raw audio "
                            "transcription that may contain romanized text of other languages (like Hindi, "
                            "Telugu, etc.), mixed languages, or transcription noise. Translate ALL of it into "
                            "pure, coherent English. Only output the final translated text."
                        ),
                    },
                    {"role": "user", "content": raw_text},
                ],
                model="llama-3.1-8b-instant",
            )

            final_text = chat_completion.choices[0].message.content.strip()
            return {"status": "success", "raw_text": raw_text, "transcription": final_text}
        except Exception as exc:
            return {"status": "error", "error": str(exc)}
