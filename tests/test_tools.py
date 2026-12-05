from app.models import CampaignDraft
from app.tools import TOOLS


def update(draft, countries=None, publisher_ids=None, budget_usd=None):
    return TOOLS["update_campaign_draft"].run(
        {"countries": countries, "publisher_ids": publisher_ids, "budget_usd": budget_usd}, draft)


def test_estimate_reach_uses_fixed_cpm():
    out = TOOLS["estimate_reach"].run(
        {"publisher_ids": ["pub_craft_mag"], "budget_usd": 300}, CampaignDraft())
    assert out["total_impressions"] == 100_000          # 300 / 3 * 1000


def test_estimate_reach_rejects_unknown_publishers_and_zero_budget():
    tool = TOOLS["estimate_reach"]
    assert "error" in tool.run({"publisher_ids": ["pub_fake"], "budget_usd": 100}, CampaignDraft())
    assert "error" in tool.run({"publisher_ids": ["pub_craft_mag"], "budget_usd": 0}, CampaignDraft())


def test_unknown_country_is_rejected():
    draft = CampaignDraft()
    out = update(draft, countries=["XX"])
    assert out["ok"] is False and draft.countries == []


def test_invented_publisher_is_rejected():
    draft = CampaignDraft()
    out = update(draft, publisher_ids=["pub_does_not_exist"])
    assert out["ok"] is False and draft.publisher_ids == []


def test_negative_budget_is_rejected():
    draft = CampaignDraft()
    out = update(draft, budget_usd=-50)
    assert out["ok"] is False and draft.budget_usd is None


def test_lowercase_country_codes_are_normalised():
    draft = CampaignDraft()
    update(draft, countries=["gb", "de"])
    assert draft.countries == ["GB", "DE"]


def test_missing_is_empty_when_all_fields_filled():
    draft = CampaignDraft()
    assert update(draft, countries=["GB"])["missing"] == ["publisher_ids", "budget_usd"]
    out = update(draft, publisher_ids=["pub_craft_mag"], budget_usd=500)
    assert out["ok"] is True and out["missing"] == []


def test_search_publishers_filters_by_topic_and_country():
    out = TOOLS["search_publishers"].run({"topic": "Crafts", "country": "de"}, CampaignDraft())
    ids = {p["id"] for p in out["publishers"]}
    assert ids == {"pub_craft_mag", "pub_arab_voices"}
