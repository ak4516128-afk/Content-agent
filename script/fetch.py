"""Apify से Instagram data ला कर dashboard/data.json update करता है।"""
import datetime, json, os, pathlib, sys, urllib.request

ROOT = pathlib.Path(__file__).resolve().parent.parent
DATA = ROOT / "dashboard" / "data.json"
CONFIG = json.loads((ROOT / "script" / "config.json").read_text(encoding="utf-8"))
TOKEN = os.environ.get("APIFY_TOKEN", "").strip()
API = "https://api.apify.com/v2/acts/apify~instagram-scraper/run-sync-get-dataset-items"


def scrape(handle, limit):
    body = json.dumps({"directUrls": [f"https://www.instagram.com/{handle}/"],
                       "resultsType": "posts", "resultsLimit": limit}).encode()
    req = urllib.request.Request(API, data=body, headers={
        "Content-Type": "application/json", "Authorization": f"Bearer {TOKEN}"})
    with urllib.request.urlopen(req, timeout=320) as r:
        items = json.load(r)
    posts = []
    for x in items:
        if x.get("error") or not x.get("timestamp"):
            continue
        likes = x.get("likesCount")
        posts.append({"date": x["timestamp"][:10], "url": x.get("url", ""),
                      "caption": x.get("caption") or "", "plays": x.get("videoPlayCount"),
                      "likes": None if likes is None or likes < 0 else likes,
                      "comments": x.get("commentsCount")})
    return sorted(posts, key=lambda p: p["date"], reverse=True)


if not TOKEN:
    sys.exit("APIFY_TOKEN नहीं मिला।")

old = json.loads(DATA.read_text(encoding="utf-8"))
old_comp = {c["handle"]: c["posts"] for c in old["competitors"]}
got = 0
competitors = []
for h in CONFIG["competitors"]:
    posts = scrape(h, CONFIG["posts_per_competitor"])
    got += len(posts)
    print(f"{h}: {len(posts)} posts")
    competitors.append({"handle": h, "posts": posts or old_comp.get(h, [])})

mine = scrape(CONFIG["me"], CONFIG["my_posts_limit"])
print(f"आपकी posts: {len(mine)}")

if not got:
    sys.exit("किसी competitor का data नहीं आया। पुराना data.json वैसा ही रखा है।")

ist = datetime.timezone(datetime.timedelta(hours=5, minutes=30))
out = {"updated": datetime.datetime.now(ist).date().isoformat(),
       "me": {"handle": CONFIG["me"], "posts": mine or old["me"]["posts"]},
       "competitors": competitors}
DATA.write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
