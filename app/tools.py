import json
import pathlib
from abc import ABC, abstractmethod

from .models import CampaignDraft

_DATA = json.loads(
    (pathlib.Path(__file__).parent.parent / "data" / "publishers.json").read_text(encoding="utf-8"))
COUNTRIES: dict[str, str] = _DATA["countries"]
PUBLISHERS: dict[str, dict] = {p["id"]: p for p in _DATA["publishers"]}


class Tool(ABC):
    """One capability the model may request. Adding a tool never changes the orchestrator."""

    name: str
    description: str
    parameters: dict

    def schema(self) -> dict:
        return {"type": "function", "function": {
            "name": self.name, "description": self.description,
            "strict": True, "parameters": self.parameters}}

    @abstractmethod
    def run(self, args: dict, draft: CampaignDraft) -> dict: ...


class ListCountries(Tool):
    name = "list_countries"
    description = "List the countries advertisers can target, as ISO codes."
    parameters = {"type": "object", "properties": {}, "required": [], "additionalProperties": False}

    def run(self, args, draft):
        return {"countries": COUNTRIES}


class SearchPublishers(Tool):
    name = "search_publishers"
    description = "Find publishers by topic and/or country. Returns ids, names and fixed CPM in USD."
    parameters = {"type": "object",
                  "properties": {"topic": {"type": ["string", "null"]},
                                 "country": {"type": ["string", "null"]}},
                  "required": ["topic", "country"], "additionalProperties": False}

    def run(self, args, draft):
        topic, country = args.get("topic"), args.get("country")
        hits = [p for p in PUBLISHERS.values()
                if (not topic or topic.lower() in p["topics"])
                and (not country or country.upper() in p["countries"])]
        return {"publishers": hits}


class EstimateReach(Tool):
    name = "estimate_reach"
    description = "Estimate impressions for a budget split evenly across the given publishers."
    parameters = {"type": "object",
                  "properties": {"publisher_ids": {"type": "array", "items": {"type": "string"}},
                                 "budget_usd": {"type": "number"}},
                  "required": ["publisher_ids", "budget_usd"], "additionalProperties": False}

    def run(self, args, draft):
        ids = [i for i in args["publisher_ids"] if i in PUBLISHERS]
        budget = args["budget_usd"]
        if not ids or budget <= 0:
            return {"error": "Need at least one known publisher and a positive budget."}
        share = budget / len(ids)
        rows = [{"publisher_id": i, "budget_usd": round(share, 2),
                 "impressions": int(share / PUBLISHERS[i]["cpm_usd"] * 1000)} for i in ids]
        return {"total_impressions": sum(r["impressions"] for r in rows), "breakdown": rows}


class UpdateDraft(Tool):
    name = "update_campaign_draft"
    description = "Save fields the advertiser explicitly confirmed. Use null for fields you are not changing."
    parameters = {"type": "object",
                  "properties": {
                      "countries": {"type": ["array", "null"], "items": {"type": "string"}},
                      "publisher_ids": {"type": ["array", "null"], "items": {"type": "string"}},
                      "budget_usd": {"type": ["number", "null"]}},
                  "required": ["countries", "publisher_ids", "budget_usd"],
                  "additionalProperties": False}

    def run(self, args, draft):
        errors = []
        if args.get("countries") is not None:
            codes = [c.upper() for c in args["countries"]]
            bad = [c for c in codes if c not in COUNTRIES]
            if bad:
                errors.append(f"Unknown country codes: {bad}")
            else:
                draft.countries = codes
        if args.get("publisher_ids") is not None:
            bad = [p for p in args["publisher_ids"] if p not in PUBLISHERS]
            if bad:
                errors.append(f"Unknown publishers: {bad}")
            else:
                draft.publisher_ids = args["publisher_ids"]
        if args.get("budget_usd") is not None:
            if args["budget_usd"] <= 0:
                errors.append("Budget must be positive.")
            else:
                draft.budget_usd = round(args["budget_usd"], 2)
        return {"ok": not errors, "errors": errors,
                "draft": draft.model_dump(), "missing": draft.missing_fields()}


TOOLS: dict[str, Tool] = {t.name: t for t in (ListCountries(), SearchPublishers(),
                                              EstimateReach(), UpdateDraft())}
