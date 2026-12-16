"""Script agent (Hindi Riddle Animation Studio के नियमों के साथ)।
Gemini से पूरा production package बना कर Telegram पर भेजता है।"""
import json, os, pathlib, sys, time, urllib.error, urllib.parse, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
HISTORY = ROOT / "script" / "history.json"
CONFIG = json.loads((ROOT / "script" / "config.json").read_text(encoding="utf-8"))
MODELS = ["gemini-flash-latest", "gemini-3.8-flash", "gemini-2.5-flash", "gemini-3.5-flash-lite", "gemini-2.5-flash-lite"]
KEY = os.environ.get("GEMINI_API_KEY", "").strip()
TOKEN = os.environ.get("TELEGRAM_BOT_TOKEN", "").strip()
CHAT = os.environ.get("TELEGRAM_CHAT_ID", "").strip()

# हर दिन अगला विषय। (विषय, auto में style)
TOPICS = [
    ("दुकानदार, ग्राहक, पैसे और छुट्टे की पहेली", "Light"),
    ("पुलिस, चोर और जासूस की पहेली", "Dark"),
    ("राजा, मंत्री और दरबार की पहेली", "Dark"),
    ("सच या झूठ बोलने वालों की पहेली", "Dark"),
    ("गाँव और रोज़मर्रा के तर्क की पहेली", "Light"),
    ("समय, दरवाज़ों, चीज़ों और गिनती की पहेली", "Light"),
]
STYLES = {
    "Light": "LIGHT ANIMATION: flat 2D vector/cartoon, चटख साफ़ रंग, भारतीय दुकान/गली/घर/बाज़ार/गाँव, "
             "दोस्ताना expressive किरदार, मोटी साफ़ outlines, सामने या तिरछा camera, हल्की हरकत "
             "(पलकें झपकना, हाथ के इशारे, सिर घुमाना, चलना, उँगली दिखाना, सामान का हिलना)।",
    "Dark": "DARK ANIMATION: flat 2D vector/cartoon (3D नहीं), गहरा maroon, burgundy, dark red, charcoal और "
            "थोड़ा सुनहरा, भारतीय महल/दरबार/क़िला/रात की गली/रहस्य, किरदार: राजा, मंत्री, पहरेदार, जासूस, "
            "साफ़ outlines, expressive चेहरे, नाटकीय पर साफ़ दिखने वाली रोशनी, हल्की हरकत। डरावना या खूनी कुछ नहीं।",
}
KEYS = ["title", "cover_text", "voiceover", "answer", "explanation", "end_card", "comment_question",
        "caption", "hashtags"]


def ask(prompt):
    body = json.dumps({"contents": [{"parts": [{"text": prompt}]}],
                       "generationConfig": {"responseMimeType": "application/json"}}).encode()
    errors = []
    for attempt in range(4):  # भीड़ हो तो रुक कर दोबारा कोशिश
        for model in MODELS:
            url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
            req = urllib.request.Request(url, data=body, headers={
                "Content-Type": "application/json", "x-goog-api-key": KEY})
            try:
                with urllib.request.urlopen(req, timeout=75) as r:
                    parts = json.load(r)["candidates"][0]["content"]["parts"]
                return json.loads("".join(p.get("text", "") for p in parts if not p.get("thought")))
            except urllib.error.HTTPError as e:
                errors.append(f"{model}: HTTP {e.code}")
            except (urllib.error.URLError, TimeoutError, KeyError, ValueError) as e:
                errors.append(f"{model}: {e}")
        if attempt < 3:
            time.sleep(30 * (attempt + 1))
    try:
        send("⚠️ Script agent: Gemini अभी बहुत व्यस्त है, script नहीं बनी। थोड़ी देर बाद दोबारा Run workflow दबाइए।")
    except Exception:
        pass
    sys.exit("Gemini से जवाब नहीं मिला:\n" + "\n".join(errors[-10:]))


def send(text):
    url = f"https://api.telegram.org/bot{TOKEN}/sendMessage"
    while text.strip():
        chunk = text[:3800]
        if len(text) > 3800 and "\n" in chunk:
            chunk = chunk[:chunk.rindex("\n")]
        body = urllib.parse.urlencode({"chat_id": CHAT, "text": chunk}).encode()
        urllib.request.urlopen(url, data=body, timeout=30).read()
        text = text[len(chunk):]


def text_of(v):
    return "\n".join(map(str, v)) if isinstance(v, list) else str(v)


if not (KEY and TOKEN and CHAT):
    sys.exit("GEMINI_API_KEY, TELEGRAM_BOT_TOKEN या TELEGRAM_CHAT_ID नहीं मिला।")

history = json.loads(HISTORY.read_text(encoding="utf-8")) if HISTORY.exists() else []
data = json.loads((ROOT / "dashboard" / "data.json").read_text(encoding="utf-8"))
top = sorted((p for c in data["competitors"] for p in c["posts"] if p.get("plays")),
             key=lambda p: p["plays"], reverse=True)[:3]
liked = [p["caption"].split("\n")[0][:100] for p in top]

topic, auto_style = TOPICS[len(history) % len(TOPICS)]
style = os.environ.get("SCRIPT_STYLE", "").strip() or CONFIG.get("script_style", "auto")
style = auto_style if style not in STYLES else style

PROMPT = f"""तुम Hindi riddle animation director और production assistant हो।
विषय: {topic}
Animation style (सिर्फ़ यही, दूसरी style मत मिलाओ): {STYLES[style]}

नियम:
- बिल्कुल नई, मौलिक पहेली और कहानी। किसी reference video की script कॉपी नहीं। लोकप्रिय videos के विषय केवल रुचि समझने के लिए हैं: {liked}
- ये titles पहले बन चुके हैं, दोहराओ मत: {history[-60:]}
- पहेली का तर्क सही हो और एक ही साफ़ जवाब हो। हर संख्या और हिसाब खुद जाँचो। अस्पष्ट हो तो दोबारा लिखो।
- प्राकृतिक बोलचाल की हिंदी, सिर्फ़ देवनागरी में (नाम भी)। चुनौतीपूर्ण पर निष्पक्ष।
- Video 9:16, 30 से 45 सेकंड। लगभग 2.2 से 2.5 शब्द प्रति सेकंड। पहले 3 सेकंड में hook।
- अंत में दर्शक से comment में जवाब माँगो और कहो कि सही जवाब Part 2 में मिलेगा।
- voiceover सिर्फ़ बोले जाने वाले शब्द हों, कोई production note नहीं।
- कहानी का माहौल और किरदार ऊपर की style के हिसाब से हों, ताकि बाद में उसकी animation बन सके।

सिर्फ़ JSON दो। सब values string हों, इन keys के साथ:
title (आकर्षक Hindi title), cover_text (छोटा, cover पर लिखने के लिए), voiceover,
answer, explanation (सरल, चरणबद्ध), end_card, comment_question, caption (पहली line title), hashtags"""

best = None
for attempt in range(3):
    s = ask(PROMPT)
    if not all(k in s for k in KEYS):
        continue
    check = ask(f"""इस पहेली को खुद शुरू से हल करो और बारीकी से जाँचो।
कहानी: {s['voiceover']}
लेखक का जवाब: {s['answer']}
लेखक की व्याख्या: {s['explanation']}
JSON दो: ok (true तभी जब पहेली साफ़ हो, जवाब सही हो, व्याख्या पूरी हो और कोई दूसरा जवाब न बनता हो), reason (Hindi में एक line)""")
    best = (s, check)
    if check.get("ok") is True:
        break
if not best:
    sys.exit("Gemini ने पूरा package नहीं दिया।")
s, check = best
ok = check.get("ok") is True

send(f"📝 Script agent · {style} · {topic}\n\n🎬 {s['title']}\n🖼️ Cover: {s['cover_text']}\n\n"
     f"🎙️ Voice-over (Bunty के लिए):\n{text_of(s['voiceover'])}")
send(f"✍️ Caption:\n{text_of(s['caption'])}\n{text_of(s['hashtags'])}\n\n🏁 End card: {text_of(s['end_card'])}\n"
     f"💬 Comment सवाल: {text_of(s['comment_question'])}")
send(f"🔒 Part 2 का जवाब: {text_of(s['answer'])}\n{text_of(s['explanation'])}\n\n"
     f"{'✅ AI जाँच: ठीक' if ok else '⚠️ AI जाँच: गड़बड़ हो सकती है, इसे post मत कीजिए'}\n{check.get('reason', '')}\n"
     "Post करने से पहले जवाब खुद भी जाँच लीजिए।")

history.append(s["title"])
HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
print("Script भेज दी गई।")
