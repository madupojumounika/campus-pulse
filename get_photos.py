"""Put this next to campuspulse.html and run: python get_photos.py"""
import sys, base64, csv, json, pathlib, time, urllib.parse, urllib.request

ITEMS = {
 "veg-thali":"vegetarian thali", "paneer-wrap":"paneer wrap", "chicken-biryani":"chicken biryani",
 "masala-dosa":"masala dosa", "egg-roll":"egg kathi roll", "curd-rice":"curd rice", "pizza":"pizza margherita",
 "burger":"hamburger", "momos":"momos plate", "sandwich":"vegetable sandwich", "noodles":"chow mein",
 "gulab-jamun":"gulab jamun", "chocolate-cake":"chocolate cake", "cold-coffee":"iced coffee",
 "fresh-juice":"fruit juice glass", "fruit-bowl":"fruit salad bowl",
 # category circles
 "biryani":"biryani", "burgers":"burger", "rolls":"kathi roll", "south":"idli sambar", "north":"chole bhature",
 "chinese":"fried rice", "sandwiches":"club sandwich", "desserts":"indian sweets", "beverages":"lassi",
 "healthy":"vegetable salad",
 # restaurant covers
 "annapurna-mess":"south indian meals", "roll-point":"frankie roll", "biryani-hub":"hyderabadi biryani",
 "slice-corner":"pizza slice", "wok-stop":"wok noodles", "sweet-sip":"milkshake",
}
RANK = int(sys.argv[sys.argv.index("--rank") + 1]) if "--rank" in sys.argv else 1  # --rank 2 uses the 2nd match
UA = {"User-Agent": "CampusPulse-student-prototype/1.0"}
def get(url):
    with urllib.request.urlopen(urllib.request.Request(url, headers=UA), timeout=30) as r:
        return r.read()

out = pathlib.Path("images/menu"); out.mkdir(parents=True, exist_ok=True)
credits = []
for slug, query in ITEMS.items():
    params = dict(action="query", format="json", generator="search", gsrnamespace=6, gsrlimit=10,
                  gsrsearch=query + " filetype:bitmap", prop="imageinfo",
                  iiprop="url|mime|extmetadata", iiurlwidth=500)
    try:
        data = json.loads(get("https://commons.wikimedia.org/w/api.php?" + urllib.parse.urlencode(params)))
        pages = sorted(data["query"]["pages"].values(), key=lambda p: p["index"])
        jp = [p["imageinfo"][0] for p in pages if p["imageinfo"][0]["mime"] == "image/jpeg"]
        info = jp[min(RANK, len(jp)) - 1]
        (out / f"{slug}.jpg").write_bytes(get(info["thumburl"]))
        meta = info.get("extmetadata", {})
        credits.append([slug, info["descriptionurl"], meta.get("Artist", {}).get("value", ""),
                        meta.get("LicenseShortName", {}).get("value", "")])
        print("ok  ", slug)
    except Exception as e:
        print("FAIL", slug, e)
    time.sleep(1)

with open("images/credits.csv", "w", newline="", encoding="utf-8") as f:
    csv.writer(f).writerows([["file", "source", "author", "license"], *credits])

# Build a copy of the app with the photos inside it
import sys
html = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith("--") else "campuspulse.html").read_text(encoding="utf-8")
old = 'src="images/menu/${n.toLowerCase().replace(/ /g,"-")}.jpg"'
if old in html:
    pics = {p.stem: "data:image/jpeg;base64," + base64.b64encode(p.read_bytes()).decode() for p in out.glob("*.jpg")}
    html = html.replace(old, 'src="${IMG[n.toLowerCase().replace(/ /g,"-")]||""}"')
    html = html.replace("const img=", "const IMG=" + json.dumps(pics) + ";\nconst img=", 1)
    pathlib.Path("campuspulse-with-photos.html").write_text(html, encoding="utf-8")
    print("Saved campuspulse-with-photos.html")
