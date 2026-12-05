from pydantic import BaseModel, Field


class CampaignDraft(BaseModel):
    """The single source of truth. The chat fills it; a wizard could fill it too."""

    countries: list[str] = Field(default_factory=list)      # ISO codes, e.g. ["GB", "DE"]
    publisher_ids: list[str] = Field(default_factory=list)
    budget_usd: float | None = None

    def missing_fields(self) -> list[str]:
        missing = []
        if not self.countries:
            missing.append("countries")
        if not self.publisher_ids:
            missing.append("publisher_ids")
        if self.budget_usd is None:
            missing.append("budget_usd")
        return missing
