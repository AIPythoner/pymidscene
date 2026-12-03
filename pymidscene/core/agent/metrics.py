"""Cumulative model usage for one agent, independent of report recording."""
from copy import deepcopy


class MetricsCollector:
    def __init__(self):
        self.totals = dict(
            totalPromptTokens=0,
            totalCompletionTokens=0,
            totalTokens=0,
            totalCachedInput=0,
            totalTimeCostMs=0,
            calls=0,
            byIntent={},
            byModel={},
        )

    def add(self, usage, model, intent, elapsed_ms):
        prompt = usage.get("prompt_tokens") or 0
        completion = usage.get("completion_tokens") or 0
        tokens = usage.get("total_tokens") or 0
        cached = (usage.get("prompt_tokens_details") or {}).get("cached_tokens") or 0
        totals = self.totals
        totals["totalPromptTokens"] += prompt
        totals["totalCompletionTokens"] += completion
        totals["totalTokens"] += tokens
        totals["totalCachedInput"] += usage.get("cached_input") or cached
        totals["totalTimeCostMs"] += elapsed_ms
        totals["calls"] += 1
        for group, key in (("byIntent", intent), ("byModel", model)):
            bucket = totals[group].setdefault(
                key, dict(promptTokens=0, completionTokens=0, totalTokens=0, calls=0)
            )
            bucket["promptTokens"] += prompt
            bucket["completionTokens"] += completion
            bucket["totalTokens"] += tokens
            bucket["calls"] += 1

    def snapshot(self):
        return deepcopy(self.totals)
