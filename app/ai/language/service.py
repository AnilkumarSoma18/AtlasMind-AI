"""Language intelligence service powered by active Groq LLMs with lazy local fallback."""

from utils.groq_client import chat_completion


class LanguageService:
    """Provides document summarization and context-grounded RAG question answering."""

    def __init__(self):
        self.llm = None

    def _get_local_llm(self):
        if self.llm is None:
            from transformers import pipeline

            self.llm = pipeline("text-generation", model="distilgpt2", max_new_tokens=60)
        return self.llm

    async def summarize_document(self, text: str):
        try:
            summary, model_id = chat_completion(
                system_prompt="You are an expert technical analyst. Summarize the provided text clearly and concisely in bullet points.",
                user_prompt=text[:6000],
                temperature=0.3,
                max_tokens=512,
            )
            return {"status": "success", "engine": f"groq ({model_id})", "summary": summary}
        except Exception:
            pipe = self._get_local_llm()
            prompt = f"Summarize the following text:\n{text[:500]}\nSummary:"
            output = pipe(prompt)
            summary = output[0]["generated_text"].replace(prompt, "").strip()
            return {"status": "success", "engine": "local-distilgpt2", "summary": summary}

    async def ask_question(self, question: str, context: str):
        try:
            answer, model_id = chat_completion(
                system_prompt=(
                    "You are AtlasMind AI, an accurate enterprise assistant. Answer the user's question "
                    "grounded strictly in the provided memory context. If the context does not contain the answer, "
                    "state what is missing clearly."
                ),
                user_prompt=f"Context:\n{context}\n\nQuestion: {question}",
                temperature=0.3,
                max_tokens=512,
            )
            return {"status": "success", "engine": f"groq ({model_id})", "answer": answer}
        except Exception:
            pipe = self._get_local_llm()
            prompt = f"Context: {context[:400]}\nQuestion: {question}\nAnswer:"
            output = pipe(prompt)
            answer = output[0]["generated_text"].replace(prompt, "").strip()
            return {"status": "success", "engine": "local-distilgpt2", "answer": answer}
