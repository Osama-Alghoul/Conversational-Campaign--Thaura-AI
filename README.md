# Campaign Chat (demo)

A small demo of a conversational alternative to a campaign setup wizard,
built on the Thaura API. An advertiser describes what they want in plain
English or Arabic; the assistant fills a campaign draft (countries,
publishers, budget) and the advertiser confirms it.

> Publishers and prices are fictional sample data, not real data.

## Design

- The LLM understands the user; the backend owns prices, validation and saving.
- Tools: `list_countries`, `search_publishers`, `estimate_reach`, `update_campaign_draft`.
- No submit or payment tool: only the user's Confirm click submits a campaign.
- Strict JSON Schema tools + server-side validation (Thaura ignores temperature).
- The Thaura client is injected into `Conversation`, so the whole loop is tested offline with a fake client.

```
app/models.py        CampaignDraft: the single source of truth
app/tools.py         Tool base class + 4 tools (prices come from data only)
app/prompts.py       system prompt
app/orchestrator.py  Conversation: model <-> tools loop, retries on 429
app/main.py          FastAPI: /api/chat, /api/confirm/{session_id}
static/              plain HTML + JS chat with a live draft card
data/publishers.json 6 fictional publishers, fixed CPM $2-$5
```

## Run

    python -m venv .venv
    source .venv/bin/activate          # Windows: .venv\Scripts\activate
    pip install -r requirements.txt
    cp .env.example .env               # then put your THAURA_API_KEY in it
    uvicorn app.main:app --reload      # open http://localhost:8000

## Test

    pytest                     # offline unit tests (fake Thaura client)
    python -m evals.run_evals  # live evals, each case run 3 times
