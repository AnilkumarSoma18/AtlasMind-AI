"""Multi-agent coordinator orchestrating Memory, Knowledge Graph, Reasoning, and Decision engines."""

from typing import Optional

from app.ai.decision.service import DecisionService
from app.ai.knowledge.service import KnowledgeService
from app.ai.language.memory import search_memory
from app.ai.reasoning.service import ReasoningService


class CoordinatorAgent:
    """Orchestrates multiple specialized cognitive engines to fulfill complex tasks."""

    def __init__(self):
        self.knowledge = KnowledgeService()
        self.reasoning = ReasoningService()
        self.decision = DecisionService()

    async def execute_complex_task(self, prompt: str, state: Optional[dict] = None):
        # 1. Retrieve relevant semantic context from Qdrant vector memory
        try:
            memories = search_memory(prompt, top_k=3)
        except Exception:
            memories = []

        # 2. Extract entities & relations from the prompt
        kg_result = await self.knowledge.extract_entities(prompt)

        # 3. Synthesize evidence across memory + extracted entities
        evidence = list(memories)
        if kg_result.get("entities"):
            entity_summary = ", ".join(f"{e['text']} ({e['label']})" for e in kg_result["entities"])
            evidence.append(f"Extracted Entities: {entity_summary}")

        reasoning_result = await self.reasoning.multi_step_reasoning(prompt, evidence)

        # 4. Recommend strategic action based on supplied or default operational state
        op_state = state or {"cpu": 55, "memory": 60, "latency_ms": 30, "error_rate": 0.4}
        decision_result = await self.decision.recommend_action(op_state)

        return {
            "status": "success",
            "prompt": prompt,
            "memory_hits": len(memories),
            "entities": kg_result.get("entities", []),
            "relations": kg_result.get("relations", []),
            "reasoning": reasoning_result,
            "decision": decision_result,
        }
