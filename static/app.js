let sessionId = null;
const log = document.querySelector("#log");
const form = document.querySelector("#form");
const input = document.querySelector("#input");
const sendBtn = document.querySelector("#send");
const confirmBtn = document.querySelector("#confirm");

function addMessage(role, text) {
  const div = document.createElement("div");
  div.className = `msg ${role}`;
  div.dir = "auto";            // Arabic or English, picked per message
  div.textContent = text;      // never innerHTML: model output is untrusted
  log.append(div);
  log.scrollTop = log.scrollHeight;
  return div;
}

function renderDraft(draft, missing) {
  document.querySelector("#countries").textContent = draft.countries.join(", ") || "—";
  document.querySelector("#publishers").textContent = draft.publisher_ids.join(", ") || "—";
  document.querySelector("#budget").textContent = draft.budget_usd ?? "—";
  confirmBtn.disabled = missing.length > 0;
}

form.addEventListener("submit", async (event) => {
  event.preventDefault();
  const text = input.value.trim();
  if (!text) return;
  addMessage("user", text);
  input.value = "";
  sendBtn.disabled = true;
  const pending = addMessage("assistant pending", "…");
  try {
    const res = await fetch("/api/chat", {
      method: "POST",
      headers: {"Content-Type": "application/json"},
      body: JSON.stringify({session_id: sessionId, message: text}),
    });
    pending.remove();
    if (!res.ok) { addMessage("error", "Something went wrong. Please try again."); return; }
    const data = await res.json();
    sessionId = data.session_id;
    addMessage("assistant", data.reply);
    renderDraft(data.draft, data.missing);
  } catch {
    pending.remove();
    addMessage("error", "Could not reach the server.");
  } finally {
    sendBtn.disabled = false;
    input.focus();
  }
});

confirmBtn.addEventListener("click", async () => {
  if (!sessionId) return;
  const res = await fetch(`/api/confirm/${sessionId}`, {method: "POST"});
  const data = await res.json();
  if (res.ok) {
    confirmBtn.disabled = true;
    addMessage("assistant", "Campaign submitted for human review.");
  } else {
    addMessage("error", `Still missing: ${JSON.stringify(data.detail)}`);
  }
});
