"""dashboard/data.json से report बना कर Telegram पर भेजता है।"""
import json, os, pathlib, sys, urllib.parse, urllib.request

TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()
DASHBOARD = "https://ak4516128-afk.github.io/Content-agent/dashboard/"


def api(method, **params):
    url = f"https://api.telegram.org/bot{TOKEN}/{method}"
    body = urllib.parse.urlencode(params).encode()
    with urllib.request.urlopen(url, data=body, timeout=30) as r:
        return json.load(r)["result"]


def find_chat():
    for u in reversed(api("getUpdates")):
        chat = u.get("message", {}).get("chat", {})
        if chat.get("type") == "private":
            return str(chat["id"])
    sys.exit("कोई message नहीं मिला: Telegram में अपने bot को 'hi' भेज कर दोबारा चलाइए।")


def build_report():
    path = pathlib.Path(__file__).resolve().parent.parent / "dashboard" / "data.json"
    d = json.loads(path.read_text(encoding="utf-8"))
    videos = [dict(p, handle=c["handle"]) for c in d["competitors"] for p in c["posts"]
              if p.get("plays") is not None]
    videos.sort(key=lambda p: p["plays"], reverse=True)
    lines = ["💡 दिमागी अड्डा report", f"Data: {d['updated']}",
             f"आपकी posts: {len(d['me']['posts'])}", "", "🔥 Competitors की top 3 videos:"]
    for i, p in enumerate(videos[:3], 1):
        title = ((p.get("caption") or "").strip().split("\n")[0])[:80]
        lines.append(f"{i}. {title}\n   {p['plays']:,} plays · @{p['handle']}\n   {p['url']}")
    lines += ["", f"Dashboard: {DASHBOARD}"]
    return "\n".join(lines)


if not TOKEN:
    sys.exit("TELEGRAM_BOT_TOKEN नहीं मिला।")

report = build_report()
chat = CHAT
if not chat:
    chat = find_chat()
    report += f"\n\n🔑 आपका Chat ID: {chat}\nइसे GitHub secret TELEGRAM_CHAT_ID में रखिए।"
api("sendMessage", chat_id=chat, text=report, disable_web_page_preview="true")
print("Report भेज दी गई।")
