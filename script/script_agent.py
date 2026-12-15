"""Script agent: Gemini से नई पहेली की script बना कर Telegram पर भेजता है।"""
import json, os, pathlib, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HISTORY = ROOT / "script" / "history.json"
MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-3.5-flash-lite"]
KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()


def ask(prompt):
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseMimeType": "application/json"}}).encode()
    errors = []
    for model in MODELS:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        req = urllib.request.Request(url, data=body, headers={
            "Content-Type": "application/json", "x-goog-api-key": KEY})
        try:
            with urllib.request.urlopen(req, timeout=120) as r:
                parts = json.load(r)["candidates"][0]["content"]["parts"]
            return json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
        except urllib.error.HTTPError as e:
            errors.append(f"{model}: HTTP {e.code} {e.read().decode(errors='replace')[:200]}")
        except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
            errors.append(f"{model}: {e}")
        time.sleep(5)
    sys.exit("Gemini से जवाब नहीं मिला:\n" + "\n".join(errors))


def send(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    body = urllib.parse.urlencode({"chat_id": CHAT, "text": text[:4000]}).encode()
    urllib.request.urlopen(url, data=body, timeout=30).read()


if not (KEY and TOKEN and CHAT):
    sys.exit("GEMINI_API_KEY, TELEGRAM_BOT_TOKEN या TELEGRAM_CHAT_ID नहीं मिला।")

history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
data = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
top = sorted((p for c in data["competitors"] for p in c["posts"] if p.get("plays")),
             key=lambda p: p["plays"], reverse=True)[:3]
styles = [p["caption"].split("\n")[0][:100] for p in top]

s = ask(f"""तुम Hindi पहेली वाले Instagram Reels के script writer हो।
30-45 सेकंड की एक नई कहानी वाली दिमागी पहेली लिखो, जिसका एक ही साफ़ सही जवाब हो।
पहले 3 सेकंड में ज़बरदस्त hook हो। अंत में कहो कि जवाब comment में लिखें, सही जवाब Part 2 में।
इन लोकप्रिय videos के विषय केवल रुचि समझने के लिए हैं, इनकी कहानी या पहेली copy मत करो: {styles}
ये titles पहले बन चुके हैं, दोहराओ मत: {history[-60:]}
सिर्फ़ JSON दो, इन keys के साथ, सब values string:
title, voiceover, scenes, cover_text, caption, hashtags, question, answer, explanation""")

check = ask(f"""इस पहेली को खुद हल करो और बारीकी से जाँचो।
कहानी: {s['voiceover']}
लेखक का जवाब: {s['answer']}
JSON दो: ok (true तभी जब पहेली साफ़ हो, जवाब सही हो और कोई दूसरा जवाब न बनता हो), reason (Hindi में एक line)""")

verdict = "✅ AI जाँच: ठीक" if check.get("ok") is True else "⚠️ AI जाँच: गड़बड़ हो सकती है"
send(f"📝 Script agent: {s['title']}\n\n🎙️ Voice text:\n{s['voiceover']}\n\n"
     f"🎬 Scenes:\n{s['scenes']}\n\n🖼️ Cover: {s['cover_text']}\n\n"
     f"✍️ Caption:\n{s['caption']}\n{s['hashtags']}")
send(f"🔒 Part 2 का जवाब: {s['answer']}\n{s['explanation']}\n\n{verdict}\n{check.get('reason', '')}\n"
     "Post करने से पहले जवाब खुद भी जाँच लीजिए।")

history.append(s["title"])
HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
print("Script भेज दी गई।")
