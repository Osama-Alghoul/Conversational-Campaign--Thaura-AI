import json
import os
import time

from dotenv import load_dotenv
from openai import OpenAI, RateLimitError

from .models import CampaignDraft
from .prompts import SYSTEM_PROMPT
from .tools import TOOLS

load_dotenv()          # reads THAURA_API_KEY from .env

MAX_TOOL_ROUNDS = 6    # stop runaway tool loops


def make_thaura_client() -> OpenAI:
    return OpenAI(base_url="https://backend.thaura.ai/v1",
                  api_key=os.environ["THAURA_API_KEY"])


class Conversation:
    def __init__(self, client=None):
        self.client = client or make_thaura_client()   # injected: tests pass a fake
        self.draft = CampaignDraft()
        self.messages = [{"role": "system", "content": SYSTEM_PROMPT}]

    def send(self, user_text: str) -> str:
        self.messages.append({"role": "user", "content": user_text})
        for _ in range(MAX_TOOL_ROUNDS):
            msg = self._call_model()
            self.messages.append(msg.model_dump(exclude_none=True))
            if not msg.tool_calls:                  # the model answered the user
                return msg.content or ""
            for call in msg.tool_calls:             # the model asked for tools
                result = self._run_tool(call)
                self.messages.append({"role": "tool", "tool_call_id": call.id,
                                      "content": json.dumps(result)})
        return "Sorry, I got stuck. Could you rephrase that?"

    def _run_tool(self, call) -> dict:
        tool = TOOLS.get(call.function.name)
        if tool is None:
            return {"error": f"Unknown tool: {call.function.name}"}
        try:
            args = json.loads(call.function.arguments or "{}")
        except json.JSONDecodeError:
            return {"error": "Arguments were not valid JSON."}
        return tool.run(args, self.draft)          # the server validates, not the model

    def _call_model(self, retries: int = 3):
        for attempt in range(retries):
            try:
                resp = self.client.chat.completions.create(
                    model="thaura", messages=self.messages,
                    tools=[t.schema() for t in TOOLS.values()], seed=7)
                return resp.choices[0].message
            except RateLimitError as err:          # 429: wait as the API says
                time.sleep(int(err.response.headers.get("retry-after", 2 ** attempt)))
        raise RuntimeError("Thaura is rate-limiting us. Try again in a minute.")
