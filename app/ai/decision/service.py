"""Multi-factor Decision Intelligence engine combining policy scoring and Groq rationale."""

from groq import Groq

from utils.config_loader import get_setting


class DecisionService:
    """Evaluates telemetry/operational states and recommends ranked strategic actions."""

    async def recommend_action(self, state: dict):
        cpu = float(state.get("cpu", 0))
        memory = float(state.get("memory", 0))
        latency_ms = float(state.get("latency_ms", 25))
        error_rate = float(state.get("error_rate", 0.5))

        # Weighted operational stress index (0 - 100)
        stress_score = min(
            100.0,
            round(0.35 * cpu + 0.30 * memory + 0.20 * min(latency_ms / 5.0, 100.0) + 0.15 * min(error_rate * 10.0, 100.0), 2),
        )

        actions = []
        if cpu >= 85 or memory >= 85:
            primary_action = "Scale Up Compute & Rebalance Load"
            priority = "CRITICAL"
            confidence = 0.94
            actions.append("Provision additional worker replicas or enable horizontal autoscaling.")
        elif latency_ms >= 200 or error_rate >= 3.0:
            primary_action = "Activate Circuit Breaker & Cache Hot Queries"
            priority = "HIGH"
            confidence = 0.89
            actions.append("Route inference requests to low-latency nodes and enable response caching.")
        elif cpu < 25 and memory < 35:
            primary_action = "Scale Down Idle Capacity"
            priority = "OPTIMIZATION"
            confidence = 0.87
            actions.append("Consolidate workloads to lower infrastructure cost while keeping warm standby.")
        else:
            primary_action = "Maintain Optimal Equilibrium"
            priority = "NORMAL"
            confidence = 0.91
            actions.append("Continue nominal monitoring; no intervention required.")

        if memory >= 80:
            actions.append("Flush stale embedding caches or offload inactive models from RAM.")
        if error_rate >= 2.0:
            actions.append("Inspect failing API routes and enable automated retry backoff.")

        rationale = (
            f"Computed operational stress index of {stress_score}/100 from CPU ({cpu}%), "
            f"Memory ({memory}%), Latency ({latency_ms}ms), and Error Rate ({error_rate}%)."
        )

        api_key = get_setting("GROQ_API_KEY")
        if api_key:
            try:
                client = Groq(api_key=api_key)
                completion = client.chat.completions.create(
                    model="llama-3.1-8b-instant",
                    messages=[
                        {
                            "role": "system",
                            "content": "You are an AI infrastructure decision advisor. Give a concise 2-sentence strategic rationale for the recommended action.",
                        },
                        {
                            "role": "user",
                            "content": f"Metrics: CPU={cpu}%, Memory={memory}%, Latency={latency_ms}ms, ErrorRate={error_rate}%. Recommended Action: {primary_action}.",
                        },
                    ],
                    temperature=0.2,
                    max_tokens=120,
                )
                rationale = completion.choices[0].message.content.strip()
            except Exception:
                pass

        return {
            "status": "success",
            "priority": priority,
            "stress_score": stress_score,
            "recommended_action": primary_action,
            "confidence": confidence,
            "action_steps": actions,
            "rationale": rationale,
        }
