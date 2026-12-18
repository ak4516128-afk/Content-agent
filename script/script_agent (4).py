"""Script agent (Hindi Riddle Animation Studio के नियमों के साथ)।
Gemini से पूरा production package बना कर Telegram पर भेजता है।"""
import json, os, pathlib, re, sys, time, urllib.error, urllib.parse, urllib.request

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
KEYS = ["title", "cover_text", "voiceover", "answer", "obvious_answer", "explanation", "end_card",
        "comment_question", "caption", "hashtags"]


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
- पहेली का तर्क सही हो और ठीक एक ही जवाब हो। सच-झूठ वाली पहेली में सारे मामले खुद लिख कर जाँचो कि दूसरा जवाब न बने। व्याख्या सीधी और साफ़ हो, बीच में 'रुकिए' जैसी सुधार की बातें न हों।
- voiceover में सिर्फ़ देवनागरी, कोई अंग्रेज़ी अक्षर नहीं, 65 से 105 शब्द। जवाब निकालने की सारी ज़रूरी जानकारी voiceover में ही बोली गई हो। हर संख्या और हिसाब खुद जाँचो। अस्पष्ट हो तो दोबारा लिखो।
- प्राकृतिक बोलचाल की हिंदी, सिर्फ़ देवनागरी में (नाम भी)। चुनौतीपूर्ण पर निष्पक्ष।
- Video 9:16, 30 से 45 सेकंड। लगभग 2.2 से 2.5 शब्द प्रति सेकंड। पहले 3 सेकंड में hook।
- अंत में दर्शक से comment में जवाब माँगो और कहो कि सही जवाब Part 2 में मिलेगा।
- voiceover सिर्फ़ बोले जाने वाले शब्द हों, कोई production note नहीं।
- ज़रूरी मोड़: पहली नज़र में एक जवाब सूझे (obvious_answer), पर सोचने पर सही जवाब उससे अलग निकले। बिना मोड़ की सीधी गणना या सीधी बात पहेली नहीं है।
- Hook: voiceover का पहला ही वाक्य चौंकाने वाला दावा या उलझन भरा सवाल हो। "अरे भाई", "नमस्ते" जैसी शुरुआत नहीं।
- ढाँचा (कहानी नहीं): hook → सामान और किरदारों के साथ छोटा सेटअप → उलझन (लोग क्या सोचेंगे) → सवाल → comment/Follow की अपील।
- cover_text: ज़्यादा से ज़्यादा 6 शब्द, उलझन या सवाल के रूप में, कोई गढ़ा हुआ आँकड़ा (जैसे 99% लोग) नहीं।
- सवाल एकदम साफ़ हो, उसमें बेमतलब या धुंधली बातें न हों।
- कहानी का माहौल और किरदार ऊपर की style के हिसाब से हों, ताकि बाद में उसकी animation बन सके।

सिर्फ़ JSON दो। सब values string हों, इन keys के साथ:
title (आकर्षक Hindi title), cover_text (छोटा, cover पर लिखने के लिए), voiceover,
answer, obvious_answer (वह गलत जवाब जो ज़्यादातर लोग पहली नज़र में कहेंगे), explanation (सरल, चरणबद्ध), end_card, comment_question, caption (पहली line title), hashtags"""

def solve(story):
    """बिना जवाब देखे पहेली हल करवाता है।"""
    return ask(f"""नीचे एक पहेली है। तुम्हें इसका जवाब नहीं दिया गया है। खुद हल करो।
हर संभावना (हर व्यक्ति/विकल्प/मामला) एक-एक करके जाँचो और देखो कि कहानी की सारी शर्तों के साथ कौन सा जवाब टिकता है।
पहेली: {story}
JSON दो: cases (string: हर संभावना की जाँच), answers (list of string: वे सभी जवाब जो सारी शर्तें पूरी करते हैं),
final (string: ठीक एक जवाब हो तो वही, वरना खाली)""")


def judge(s, solved):
    return ask(f"""लेखक का जवाब: {s['answer']}
लेखक की व्याख्या: {s['explanation']}
तीन स्वतंत्र solvers के नतीजे: {json.dumps(solved, ensure_ascii=False)}
जाँचो और JSON दो: ok (true तभी जब हर solver को ठीक एक जवाब मिला हो, और वह सब लेखक के जवाब के बराबर हो,
और व्याख्या साफ़, पूरी और बिना अंतर्विरोध के हो), reason (Hindi में एक line)""")


def rate(s):
    return ask(f"""तुम Instagram पहेली-Reels के सख़्त संपादक हो। इस पहेली को परखो।
voice-over: {text_of(s['voiceover'])}
cover: {text_of(s['cover_text'])}
सही जवाब: {s['answer']}
पहली नज़र का जवाब: {s['obvious_answer']}
JSON दो:
has_twist (true तभी जब पहली नज़र का जवाब सही जवाब से सचमुच अलग हो और मोड़ वाकई हो),
hook (1 से 5: पहला वाक्य कितना रोकता है), difficulty (1 से 5: सोचने लायक है पर निष्पक्ष, 1 = बहुत आसान),
curiosity (1 से 5: comment में जवाब लिखने का मन होगा या नहीं), reason (Hindi में एक line: सबसे बड़ी कमी)""")


def basic_problem(s):
    v = text_of(s["voiceover"])
    words = len(v.split())
    if re.search(r"[A-Za-z]", v):
        return "voice-over में अंग्रेज़ी अक्षर हैं"
    if not 60 <= words <= 115:
        return f"voice-over {words} शब्दों का है (60 से 115 चाहिए)"
    return ""


verified = None
reasons = []
ATTEMPTS = 5
rating = {}
for attempt in range(ATTEMPTS):
    feedback = ("\n\nपिछली कोशिशों की कमियाँ (इन्हें दोहराओ मत): " + "; ".join(reasons[-3:])) if reasons else ""
    s = ask(PROMPT + feedback)
    if not all(k in s for k in KEYS):
        reasons.append("package अधूरा")
        continue
    problem = basic_problem(s)
    if problem:
        reasons.append(problem)
        continue
    time.sleep(2)
    rating = rate(s)
    try:
        low = min(int(rating["hook"]), int(rating["difficulty"]), int(rating["curiosity"]))
    except (KeyError, TypeError, ValueError):
        low = 0
    if rating.get("has_twist") is not True or low < 4:
        reasons.append(f"'{s['title']}' कमज़ोर (मोड़/hook/मुश्किल में से कुछ 4 से कम): {rating.get('reason', '')}")
        continue
    solved = []
    for _ in range(3):
        time.sleep(3)
        r = solve(text_of(s["voiceover"]))
        solved.append({"answers": r.get("answers"), "final": r.get("final")})
    if any(not isinstance(x["answers"], list) or len(x["answers"]) != 1 for x in solved):
        reasons.append(f"'{s['title']}': solvers को एक से ज़्यादा या कोई जवाब नहीं मिला")
        continue
    check = judge(s, solved)
    if check.get("ok") is True:
        verified = s
        break
    reasons.append(f"'{s['title']}': {check.get('reason', '')}")

if not verified:
    send(f"⚠️ Script agent: {ATTEMPTS} कोशिशों में कोई पहेली पक्की जाँच में पास नहीं हुई, इसलिए आज कुछ नहीं भेज रहा "
         "(गलत पहेली से बेहतर है कि कोई पहेली न आए)।\nदोबारा Run workflow दबाइए।\n\nकारण:\n" + "\n".join(reasons[-4:]))
    print("कोई पहेली पास नहीं हुई।")
    sys.exit(0)

s = verified
check = {"reason": "3 स्वतंत्र AI solvers ने जवाब देखे बिना हल किया, सबको एक ही जवाब मिला।"}

send(f"📝 Script agent · {style} · {topic}\n\n🎬 {s['title']}\n🖼️ Cover: {s['cover_text']}\n\n"
     f"🎙️ Voice-over (Bunty के लिए):\n{text_of(s['voiceover'])}")
send(f"✍️ Caption:\n{text_of(s['caption'])}\n{text_of(s['hashtags'])}\n\n🏁 End card: {text_of(s['end_card'])}\n"
     f"💬 Comment सवाल: {text_of(s['comment_question'])}")
send(f"🔒 Part 2 का जवाब: {text_of(s['answer'])}\n"
     f"🙈 पहली नज़र में लोग कहेंगे: {text_of(s['obvious_answer'])}\n{text_of(s['explanation'])}\n\n"
     f"⭐ Hook {rating.get('hook')}/5 · मुश्किल {rating.get('difficulty')}/5 · जिज्ञासा {rating.get('curiosity')}/5\n"
     f"✅ {check['reason']}\nफिर भी post से पहले जवाब खुद जाँच लीजिए।")

history.append(s["title"])
HISTORY.write_text(json.dumps(history, ensure_ascii=False, indent=1), encoding="utf-8")
print("Script भेज दी गई।")
