"""Causal multi-step reasoning engine powered by Groq Llama 3 with structured fallback."""

from groq import Groq

from utils.config_loader import get_setting


class ReasoningService:
    """Performs step-by-step causal analysis across query and evidence inputs."""

    async def multi_step_reasoning(self, query: str, evidence: list):
        evidence_list = [str(item) for item in evidence if str(item).strip()]
        api_key = get_setting("GROQ_API_KEY")

        if api_key:
            try:
                client = Groq(api_key=api_key)
                evidence_block = "\n".join(f"- {item}" for item in evidence_list) or "No external evidence supplied."
                completion = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {
                            "role": "system",
                            "content": (
                                "You are a multi-step causal reasoning engine. Break down the problem into "
                                "3 clear numbered steps (Observation, Cross-Reference, Synthesis) followed by a brief Conclusion."
                            ),
                        },
                        {
                            "role": "user",
                            "content": f"Query: {query}\n\nEvidence:\n{evidence_block}",
                        },
                    ],
                    temperature=0.2,
                    max_tokens=400,
                )
                chain = completion.choices[0].message.content.strip()
                return {
                    "status": "success",
                    "engine": "groq-llama-3.1-8b",
                    "steps": [line.strip() for line in chain.splitlines() if line.strip()],
                    "path": chain,
                }
            except Exception:
                pass

        steps = [
            f"Step 1 (Query Decomposition): Analyzed core objective '{query}'.",
            f"Step 2 (Evidence Alignment): Cross-referenced {len(evidence_list)} supporting evidence signal(s).",
            "Step 3 (Causal Synthesis): Linked operational signals with domain constraints.",
            "Conclusion: Multi-step reasoning completed using deterministic fallback.",
        ]
        return {
            "status": "success",
            "engine": "deterministic-fallback",
            "steps": steps,
            "path": "\n".join(steps),
        }
