"""Language intelligence service powered by Groq Llama 3 with local Transformers fallback."""

from groq import Groq
from transformers import pipeline

from utils.config_loader import get_setting


class LanguageService:
    """Provides document summarization and context-grounded RAG question answering."""

    def __init__(self):
        self.llm = None

    def _get_local_llm(self):
        if self.llm is None:
            self.llm = pipeline("text-generation", model="distilgpt2", max_new_tokens=60)
        return self.llm

    def _ask_groq(self, system_prompt: str, user_prompt: str) -> str:
        api_key = get_setting("GROQ_API_KEY")
        if not api_key:
            raise ValueError("Groq API key not configured")
        client = Groq(api_key=api_key)
        completion = client.chat.completions.create(
            model="llama-3.1-8b-instant",
            messages=[
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            temperature=0.3,
            max_tokens=512,
        )
        return completion.choices[0].message.content.strip()

    async def summarize_document(self, text: str):
        try:
            summary = self._ask_groq(
                "You are an expert technical analyst. Summarize the provided text clearly and concisely in bullet points.",
                text[:6000],
            )
            return {"status": "success", "engine": "groq-llama-3.1-8b", "summary": summary}
        except Exception:
            pipe = self._get_local_llm()
            prompt = f"Summarize the following text:\n{text[:500]}\nSummary:"
            output = pipe(prompt)
            summary = output[0]["generated_text"].replace(prompt, "").strip()
            return {"status": "success", "engine": "local-distilgpt2", "summary": summary}

    async def ask_question(self, question: str, context: str):
        try:
            answer = self._ask_groq(
                "You are AtlasMind AI, an accurate enterprise assistant. Answer the user's question grounded strictly in the provided memory context. If the context does not contain the answer, state what is missing clearly.",
                f"Context:\n{context}\n\nQuestion: {question}",
            )
            return {"status": "success", "engine": "groq-llama-3.1-8b", "answer": answer}
        except Exception:
            pipe = self._get_local_llm()
            prompt = f"Context: {context[:400]}\nQuestion: {question}\nAnswer:"
            output = pipe(prompt)
            answer = output[0]["generated_text"].replace(prompt, "").strip()
            return {"status": "success", "engine": "local-distilgpt2", "answer": answer}
