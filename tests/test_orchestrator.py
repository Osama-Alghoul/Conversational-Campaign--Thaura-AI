import itertools
import json
from types import SimpleNamespace as NS

from app.orchestrator import MAX_TOOL_ROUNDS, Conversation


class FakeMessage(NS):
    def model_dump(self, exclude_none=True):
        d = {"role": "assistant", "content": self.content}
        if self.tool_calls:
            d["tool_calls"] = [{"id": c.id, "type": "function",
                                "function": {"name": c.function.name,
                                             "arguments": c.function.arguments}}
                               for c in self.tool_calls]
        return d


class FakeClient:
    """Returns scripted messages in order, like a recorded Thaura conversation."""

    def __init__(self, scripted):
        self._scripted = iter(scripted)
        self.calls = 0
        self.chat = NS(completions=NS(create=self._create))

    def _create(self, **kwargs):
        self.calls += 1
        return NS(choices=[NS(message=next(self._scripted))])


def tool_call(call_id, name, arguments):
    return NS(id=call_id, function=NS(name=name, arguments=arguments))


def test_tool_call_updates_the_draft():
    call = tool_call("c1", "update_campaign_draft", json.dumps(
        {"countries": ["gb"], "publisher_ids": None, "budget_usd": 500}))
    fake = FakeClient([FakeMessage(content=None, tool_calls=[call]),
                       FakeMessage(content="Saved. Which publishers?", tool_calls=None)])
    conv = Conversation(client=fake)
    assert conv.send("UK, 500 dollars") == "Saved. Which publishers?"
    assert conv.draft.countries == ["GB"] and conv.draft.budget_usd == 500


def test_unknown_tool_and_bad_json_return_errors_to_the_model():
    calls = [tool_call("c1", "set_cpm", "{}"),
             tool_call("c2", "update_campaign_draft", "{not json")]
    fake = FakeClient([FakeMessage(content=None, tool_calls=calls),
                       FakeMessage(content="Sorry, let me try again.", tool_calls=None)])
    conv = Conversation(client=fake)
    conv.send("hi")
    tool_results = [json.loads(m["content"]) for m in conv.messages if m["role"] == "tool"]
    assert tool_results == [{"error": "Unknown tool: set_cpm"},
                            {"error": "Arguments were not valid JSON."}]
    assert conv.draft.missing_fields() == ["countries", "publisher_ids", "budget_usd"]


def test_runaway_tool_loop_is_stopped():
    looping = FakeMessage(content=None, tool_calls=[tool_call("c", "list_countries", "{}")])
    fake = FakeClient(itertools.repeat(looping))
    conv = Conversation(client=fake)
    assert conv.send("hi").startswith("Sorry, I got stuck")
    assert fake.calls == MAX_TOOL_ROUNDS
