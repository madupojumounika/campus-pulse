import csv, io, json, mimetypes, os, random, re, secrets, sqlite3, tempfile, threading, time, urllib.request
from datetime import date, datetime, timedelta, time as dtime
from pathlib import Path
from flask import Flask, Response, abort, jsonify, request, send_from_directory
from sklearn.ensemble import RandomForestRegressor
from werkzeug.middleware.proxy_fix import ProxyFix
from werkzeug.security import check_password_hash, generate_password_hash

ROOT = Path(__file__).parent

def load_env():
    try:
        from dotenv import load_dotenv
        load_dotenv(override=False)
    except ImportError:
        pass

def s3_bucket():
    return os.getenv("S3_BUCKET", "").strip()

def s3_client():
    import boto3
    region = os.getenv("AWS_REGION", "").strip() or None
    return boto3.client("s3", region_name=region)

def s3_upload_bytes(key, data, content_type):
    bucket = s3_bucket()
    if not bucket:
        return None
    s3_client().put_object(Bucket=bucket, Key=key, Body=data, ContentType=content_type)
    return key
PRICE = [90,80,150,60,70,55,149,99,80,65,95,45,90,70,50,75]
CAT = ["Meals","Snacks","Meals","Breakfast","Snacks","Meals"] + ["Snacks"]*10
SLOTS = ["12:30","13:30","19:00"]
NEXT = {"Placed":["Accepted","Rejected"],"Accepted":["Preparing"],"Preparing":["Ready"],"Ready":["Completed"]}
RESTO = {"restaurant":"Annapurna Mess","rollpoint":"Roll Point","biryani":"Biryani Hub","slice":"Slice Corner","wokstop":"Wok Stop","sweetsip":"Sweet Sip"}
ROLES = {"student1":"student","student2":"student",**{u:"restaurant" for u in RESTO},"admin":"admin"}
owns = lambda u, i: u not in RESTO or REST[i] == RESTO[u]

NAMES = ["Veg thali","Paneer wrap","Chicken biryani","Masala dosa","Egg roll","Curd rice","Pizza","Burger","Momos","Sandwich","Noodles","Gulab jamun","Chocolate cake","Cold coffee","Fresh juice","Fruit bowl"]
VEG = [1,1,0,1,0,1,1,0,1,1,1,1,0,1,1,1]
REST = ["Annapurna Mess","Roll Point","Biryani Hub","Annapurna Mess","Roll Point","Annapurna Mess"] + ["Slice Corner"]*2 + ["Wok Stop","Slice Corner","Wok Stop"] + ["Sweet Sip"]*5
TAG = ["North Indian","Rolls","Biryani","South Indian","Rolls","South Indian","Pizza","Burgers","Momos","Sandwiches","Chinese","Desserts","Desserts","Beverages","Beverages","Healthy Meals"]
WIN = {"Breakfast":(450,600),"Lunch":(690,870),"Dinner":(1140,1290)}
NOW = "Right away"
PAY = ("UPI", "Card", "Pay at pickup", "MealPass")
COUPONS = [("SAVE10",1,"₹10 off orders over ₹100","flat",10,0,100),("SAVE25",3,"₹25 off orders over ₹200","flat",25,0,200),
           ("FREEDEL",5,"Free service fee","fee",0,0,0),("LOYAL15",10,"15% off, up to ₹60","pct",15,60,0)]
def month_key(today=None): return (today or date.today()).strftime("%Y-%m")
def next_reset(today=None):
    t = today or date.today(); return (t.replace(day=1) + timedelta(days=32)).replace(day=1)
def coupon_list(d, u, today=None):
    """Loyalty coupons reset every calendar month: only this month's orders count and usage is tracked per month."""
    mk = month_key(today)
    n = sum(1 for o in d["orders"] if o.get("by") == u and str(o.get("date", "")).startswith(mk))
    used = d.setdefault("used", {}).get(u, [])
    return n, [{"code":c,"need":k,"desc":t,"kind":kd,"v":v,"cap":cap,"min":mn,"earned":n >= k,"used":f"{mk}:{c}" in used} for c,k,t,kd,v,cap,mn in COUPONS]
def discount(c, sub, fee):
    return min(c["v"], sub) if c["kind"] == "flat" else fee if c["kind"] == "fee" else min(sub*c["v"]/100, c["cap"])

def check_slot(day, hhmm, loc, now=None):
    """Pre-order rules: inside a meal window, 1 hour notice, no later than tomorrow's breakfast."""
    now = now or datetime.now()
    if day not in ("today", "tomorrow") or not re.fullmatch(r"([01]\d|2[0-3]):[0-5]\d", str(hhmm)): raise ValueError("Choose today or tomorrow and a valid time")
    if not re.fullmatch(r"[A-Za-z0-9 ,.\-]{2,60}", str(loc)): raise ValueError("Enter a pickup location (letters, numbers, spaces)")
    h, m = map(int, hhmm.split(":"))
    if not any(a <= h*60+m <= b for a, b in WIN.values()): raise ValueError("Pick a time in breakfast 07:30-10:00, lunch 11:30-14:30 or dinner 19:00-21:30")
    when = datetime.combine(now.date() + timedelta(day == "tomorrow"), dtime(h, m))
    if when < now + timedelta(hours=1): raise ValueError("Pre-orders need at least 1 hour notice")
    if when > datetime.combine(now.date() + timedelta(1), dtime(10, 0)): raise ValueError("Pre-orders open only until tomorrow's breakfast")
    return f"{'Tomorrow' if day == 'tomorrow' else 'Today'} {hhmm} @ {loc}"

def llm(msgs, system, tools):
    """Groq chat call (OpenAI-compatible). Accepts and returns Anthropic-style blocks so the agent loop stays unchanged."""
    m = [{"role": "system", "content": system}]
    for x in msgs:
        c = x["content"]
        if isinstance(c, str): m.append({"role": x["role"], "content": c}); continue
        if x["role"] == "assistant":
            calls = [{"id": k["id"], "type": "function", "function": {"name": k["name"], "arguments": json.dumps(k["input"])}} for k in c if k["type"] == "tool_use"]
            m.append({"role": "assistant", "content": " ".join(k["text"] for k in c if k["type"] == "text") or None, **({"tool_calls": calls} if calls else {})})
        else:
            m += [{"role": "tool", "tool_call_id": k["tool_use_id"], "content": k["content"]} for k in c]
    body = {"model": os.getenv("AGENT_MODEL", "openai/gpt-oss-20b"), "max_tokens": 1000, "messages": m,
            "tools": [{"type": "function", "function": {"name": t["name"], "description": t["description"], "parameters": t["input_schema"]}} for t in tools]}
    req = urllib.request.Request("https://api.groq.com/openai/v1/chat/completions", json.dumps(body).encode(),
        {"Authorization": "Bearer " + os.environ["GROQ_API_KEY"], "Content-Type": "application/json", "User-Agent": "campuspulse/1.0"})
    msg = json.load(urllib.request.urlopen(req, timeout=40))["choices"][0]["message"]
    out = [{"type": "text", "text": msg["content"]}] if msg.get("content") else []
    for c in msg.get("tool_calls") or []:
        out.append({"type": "tool_use", "id": c["id"], "name": c["function"]["name"], "input": json.loads(c["function"]["arguments"] or "{}")})
    return {"content": out}

TOOLS = [
 {"name":"search_menu","description":"Search the campus menu. Also applies the same filters to the student's screen.","input_schema":{"type":"object","properties":{"query":{"type":"string"},"category":{"type":"string","enum":["Biryani","Pizza","Burgers","Rolls","South Indian","North Indian","Chinese","Momos","Sandwiches","Desserts","Beverages","Healthy Meals"]},"veg":{"type":"boolean"},"max_price":{"type":"number"}}}},
 {"name":"propose_order","description":"Prepare a pre-order DRAFT for the student to review. It does not place or pay for anything.","input_schema":{"type":"object","properties":{"items":{"type":"array","items":{"type":"object","properties":{"id":{"type":"integer"},"qty":{"type":"integer"}},"required":["id","qty"]}},"day":{"type":"string","enum":["today","tomorrow"]},"time":{"type":"string","description":"24h HH:MM"},"location":{"type":"string"}},"required":["items","day","time","location"]}}]

def train():
    """Random forest on SYNTHETIC history; the last 14 days are held out."""
    rnd, rows = random.Random(7), []
    base = [rnd.randint(8, 25) for _ in PRICE]
    for day in range(90):
        for i in range(len(PRICE)):
            for s in range(3):
                y = base[i]*[.8,1,.6][s]*(.6 if day % 7 > 4 else 1) + rnd.gauss(0, 2)
                rows.append(([i, s, day % 7], max(0, round(y))))
    cut = 76*len(PRICE)*3
    X, y = zip(*rows)
    model = RandomForestRegressor(n_estimators=40, min_samples_leaf=4, random_state=7).fit(X[:cut], y[:cut])
    mae = sum(abs(a-b) for a, b in zip(model.predict(X[cut:]), y[cut:])) / len(y[cut:])
    return model, rows, round(float(mae), 2)

def create_app(db_path=ROOT/"campus.db", password=None):
    app = Flask(__name__); app.config["MAX_CONTENT_LENGTH"] = 100_000
    if os.getenv("TRUST_PROXY") == "1":
        app.wsgi_app = ProxyFix(app.wsgi_app, x_for=1, x_proto=1, x_host=1)
    pw = generate_password_hash(password or os.getenv("DEMO_PASSWORD") or "demo123")
    tokens, lock, attempts = {}, threading.Lock(), {}
    model, rows, mae = train()
    db = sqlite3.connect(db_path, check_same_thread=False)
    db.execute("create table if not exists s(id integer primary key, doc text)")
    seed = {"v":1,"groups":[],"orders":[],"votes":{"Meals":14,"Snacks":11,"Breakfast":6},"voters":{},"off":{},
            "prices":[None]*len(PRICE),"surplus":[],"ann":"Food poll is open.","plans":{},"used":{},
            "profiles":{u:{"name":{"student":"Demo Student","restaurant":"Demo Restaurant","admin":"Demo Admin"}[r],"phone":"90000000%02d"%k} for k,(u,r) in enumerate(ROLES.items())}}
    db.execute("insert or ignore into s values(1,?)", (json.dumps(seed),)); db.commit()
    db.execute("create table if not exists users(name text primary key, hash text, role text)")
    for u0, r0 in ROLES.items(): db.execute("insert or ignore into users values(?,?,?)", (u0, pw, r0))
    db.commit()
    role_of = lambda u: (db.execute("select role from users where name=?", (u,)).fetchone() or [None])[0]
    save = lambda d: (db.execute("update s set doc=?", (json.dumps(d),)), db.commit())
    def load():
        d = json.loads(db.execute("select doc from s").fetchone()[0])
        for k, v in seed.items(): d.setdefault(k, json.loads(json.dumps(v)))
        return d

    def user(*roles):
        tok = request.headers.get("Authorization", "").removeprefix("Bearer ")
        u, exp = tokens.get(tok, (None, 0))
        if not u or exp < time.time(): abort(401, "Please sign in again")
        if roles and role_of(u) not in roles: abort(403, "Not allowed")
        return u

    def need(ok, msg="Not allowed"):
        if not ok: abort(400, msg)

    for code in (400, 401, 403, 404, 413, 429, 502):
        app.register_error_handler(code, lambda e: (jsonify(error=e.description), e.code))

    def session(u):
        t = secrets.token_urlsafe(24); tokens[t] = (u, time.time() + 43200)
        return jsonify(token=t, user=u, role=role_of(u))

    @app.post("/api/login")
    def login():
        b = request.get_json(silent=True) or {}
        u = str(b.get("user", "")).strip().lower(); key = (request.remote_addr, u)
        fails = [x for x in attempts.get(key, []) if x > time.time() - 300]
        if len(fails) >= 5: abort(429, "Too many attempts. Try again in a few minutes.")
        row = db.execute("select hash from users where name=?", (u,)).fetchone()
        if not row or not check_password_hash(row[0], str(b.get("password", ""))):
            attempts[key] = fails + [time.time()]; abort(401, "Wrong username or password")
        return session(u)

    @app.post("/api/register")
    def register():
        b = request.get_json(silent=True) or {}
        u, n, ph, p = (str(b.get(k, "")).strip() for k in ("user", "name", "phone", "password"))
        u = u.lower()
        need(re.fullmatch(r"[a-z0-9_]{3,20}", u), "Username: 3-20 letters, numbers or _")
        need(re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,39}", n), "Enter your name (letters only)")
        need(re.fullmatch(r"[6-9]\d{9}", ph), "Enter a 10-digit mobile number")
        need(8 <= len(p) <= 64, "Password must be 8 or more characters")
        with lock:
            need(not db.execute("select 1 from users where name=?", (u,)).fetchone(), "That username is taken")
            db.execute("insert into users values(?,?,?)", (u, generate_password_hash(p), "student"))
            d = load(); d["profiles"][u] = {"name": n, "phone": ph}; save(d)
        return session(u)

    @app.post("/api/logout")
    def logout():
        user(); tokens.pop(request.headers["Authorization"].removeprefix("Bearer "), None); return jsonify(ok=True)

    @app.post("/api/password")
    def password():
        u = user(); b = request.get_json(silent=True) or {}
        row = db.execute("select hash from users where name=?", (u,)).fetchone()
        need(check_password_hash(row[0], str(b.get("old", ""))), "Current password is wrong")
        need(8 <= len(str(b.get("new", ""))) <= 64, "New password must be 8 or more characters")
        db.execute("update users set hash=? where name=?", (generate_password_hash(b["new"]), u)); db.commit()
        me = request.headers["Authorization"].removeprefix("Bearer ")
        for t in [t for t, (x, _) in tokens.items() if x == u and t != me]: tokens.pop(t)
        return jsonify(ok=True)

    def view(d, u):
        mine = [g for g in d["groups"] if u in g["people"] and u not in g["gone"]]
        n, cl = coupon_list(d, u)
        cust = lambda o: d["profiles"].get(o.get("by"), {})
        price = lambda i: d["prices"][i] or PRICE[i]
        orders = [{**o, "id": k} for k, o in enumerate(d["orders"])]
        if role_of(u) == "student":
            codes = {g["code"] for g in d["groups"] if u in g["people"]}
            orders = [o for o in orders if o.get("by") == u or o.get("code") in codes]
        elif u in RESTO:
            orders = [{**o, "items": [x for x in o["items"] if REST[x["i"]] == RESTO[u]], "cust": cust(o)} for o in orders]
            orders = [{**o, "total": sum(price(x["i"])*x["n"] for x in o["items"])} for o in orders if o["items"]]
        else: orders = [{**o, "cust": cust(o)} for o in orders]
        drop = ("tries",) if role_of(u) == "student" else ("otp", "tries")
        orders = [{k: v for k, v in o.items() if k not in drop} for o in orders]
        return {**{k: d[k] for k in ("v","votes","off","prices","surplus","ann")}, "orders": orders, "profile": d["profiles"].get(u),
                "group": mine[-1] if mine else None, "vote": d["voters"].get(u), "plan": d["plans"].get(u) if isinstance(d["plans"].get(u), dict) else None, "me": u, "coupons": cl, "ocount": n,
                "cmonth": date.today().strftime("%B %Y"), "creset": f"1 {next_reset():%B %Y}"}

    @app.get("/api/state")
    def state(): return jsonify(view(load(), user()))

    @app.post("/api/<a>")
    def act(a):
        b = request.get_json() or {}
        allowed = {"create":"student","join":"student","gadd":"student","rm":"student","lock":"student","place":"student",
                   "new":"student","order":"student","vote":"student","plan":"student","claim":"student",
                   "st":"restaurant","preorder":"student","buy":"student","profile":None,"delete":"student","tog":"restaurant","price":"restaurant","list":"restaurant","ann":"admin"}
        if a not in allowed: abort(404)
        u = user(*([allowed[a]] if allowed[a] else []))
        with lock:
            d = load()
            g = view(d, u)["group"]
            if g: g = next(x for x in d["groups"] if x["code"] == g["code"])
            if a in ("create","join","place","order","preorder"): need(d["profiles"].get(u, {}).get("phone"), "Add your phone number in Profile first")
            price = lambda i: d["prices"][i] or PRICE[i]
            def item(v):
                i = int(v); need(0 <= i < len(PRICE) and not d["off"].get(str(i)), "Item unavailable"); return i
            def charge(items, pay, code):
                sub, fee, off = sum(price(x["i"])*x["n"] for x in items), 20, 0
                if code:
                    c = next((c for c in coupon_list(d, u)[1] if c["code"] == code), None)
                    need(c and c["earned"] and not c["used"] and sub >= c["min"], "Coupon not available")
                    off = discount(c, sub, fee); mk = month_key()
                    d["used"][u] = [x for x in d["used"].get(u, []) if x.startswith(mk + ":")] + [f"{mk}:{code}"]
                if pay == "MealPass":
                    p = d["plans"].get(u); need(isinstance(p, dict) and p["active"] and p["left"] > 0, "No active MealPass meals left"); p["left"] -= 1
                return max(0, sub + fee - off)
            def add_order(**o):
                d["orders"].append({**o, "otp": f"{secrets.randbelow(10000):04d}", "status":"Placed", "date":date.today().isoformat()})
            if a == "create":
                need(b.get("slot") in SLOTS + [NOW], "Bad slot")
                d["groups"].append({"title":str(b.get("title") or "Hostel lunch")[:60], "slot":b["slot"],
                    "code":"CP"+secrets.token_hex(3).upper(), "people":[u], "items":[], "gone":[], "status":"Collecting"})
            elif a == "join":
                t = next((x for x in d["groups"] if x["code"] == str(b.get("code","")).upper() and x["status"] == "Collecting"), None)
                need(t and u not in t["people"], "Invalid code or already joined"); t["people"].append(u)
            elif a == "gadd":
                need(g and g["status"] == "Collecting"); i = item(b["v"])
                x = next((x for x in g["items"] if x["i"] == i and x["who"] == u), None)
                if x: x["n"] += 1
                else: g["items"].append({"i":i, "n":1, "who":u})
            elif a == "rm":
                k = int(b["v"]); need(g and g["status"] == "Collecting" and 0 <= k < len(g["items"]) and g["items"][k]["who"] == u, "You can remove only your own items")
                g["items"].pop(k)
            elif a in ("lock","place"):
                need(g and g["people"][0] == u and g["items"] and g["status"] == ("Collecting" if a == "lock" else "Ready to place"), "Only the creator can do this")
                if a == "lock": g["status"] = "Ready to place"
                else:
                    g["status"] = "Placed"; s = sum(price(x["i"])*x["n"] for x in g["items"])
                    add_order(by=u, group=g["title"], code=g["code"], items=g["items"], slot=g["slot"], total=s-(s*.1 if s >= 400 else 0)+40)
            elif a == "new":
                if g: g["gone"].append(u)
            elif a == "order":
                items = [{"i":item(x["i"]), "n":int(x["n"])} for x in b.get("items", [])]
                need(items and all(0 < x["n"] <= 20 for x in items) and b.get("slot") in SLOTS + [NOW] and b.get("pay") in PAY, "Invalid order")
                add_order(by=u, items=items, slot=b["slot"], total=charge(items, b["pay"], b.get("coupon")), pay=b["pay"])
            elif a == "st":
                k, s = str(b["v"]).split(":"); k = int(k)
                need(0 <= k < len(d["orders"]) and s in NEXT.get(d["orders"][k]["status"], []), "Invalid status change")
                o = d["orders"][k]; need(u not in RESTO or any(REST[x["i"]] == RESTO[u] for x in o["items"]), "Not your order")
                if s == "Completed":
                    need(o.get("tries", 0) < 5, "Too many wrong codes. Contact support.")
                    if str(b.get("code", "")) != o.get("otp", "x"): o["tries"] = o.get("tries", 0) + 1; save(d); abort(400, "Wrong delivery code")
                o["status"] = s
                for x in d["groups"]:
                    if x["code"] == o.get("code"): x["status"] = s
            elif a == "vote":
                v = b.get("v"); need(v in d["votes"], "Unknown choice"); old = d["voters"].pop(u, None)
                if old: d["votes"][old] -= 1
                if old != v: d["votes"][v] += 1; d["voters"][u] = v
            elif a == "plan":
                p = d["plans"].get(u); need(isinstance(p, dict) and p["left"] > 0, "You have no MealPass"); p["active"] = not p["active"]
            elif a == "buy":
                spec = {"Daily": (99, 1), "Weekly": (549, 6), "Monthly": (1999, 24)}.get(b.get("v")); cur = d["plans"].get(u)
                need(spec and b.get("pay") in ("UPI", "Card"), "Choose a plan and a payment method")
                need(not (isinstance(cur, dict) and cur["left"] > 0), "Use up your current pass first")
                d["plans"][u] = {"name": b["v"], "left": spec[1], "price": spec[0], "active": True}
            elif a == "tog":
                k = str(int(b["v"])); need(0 <= int(k) < len(PRICE) and owns(u, int(k)), "Not your item"); d["off"][k] = not d["off"].get(k)
            elif a == "price":
                i, p = int(b["i"]), float(b["v"]); need(0 <= i < len(PRICE) and owns(u, i) and 0 < p <= 2000, "Bad price or not your item"); d["prices"][i] = p
            elif a == "claim":
                k = int(b["v"]); need(0 <= k < len(d["surplus"]), "Gone")
                s = d["surplus"][k]; need(s["n"] > 0 and s["exp"] > __import__("time").time()*1000, "Deal expired"); s["n"] -= 1
            elif a == "list":
                i, n, p = item(b["i"]), int(b["n"]), float(b["p"])
                need(owns(u, i) and 0 < n <= 100 and 0 < p < price(i), "Bad listing or not your item")
                d["surplus"].append({"i":i, "n":n, "p":p, "exp":int(__import__("time").time()*1000)+7200000})
            elif a == "preorder":
                items = [{"i":item(x["i"]), "n":int(x["n"])} for x in b.get("items", [])]
                need(items and all(0 < x["n"] <= 20 for x in items) and b.get("pay") in PAY, "Invalid pre-order")
                try: slot = check_slot(b.get("day"), b.get("time"), b.get("loc"))
                except ValueError as e: abort(400, str(e))
                add_order(by=u, items=items, slot=slot, total=charge(items, b["pay"], b.get("coupon")), pay=b["pay"], pre=True)
            elif a == "delete":
                need(g and g["people"][0] == u and g["status"] in ("Collecting", "Ready to place"), "Only the creator can delete an open group"); d["groups"].remove(g)
            elif a == "profile":
                n, ph = str(b.get("name", "")).strip(), str(b.get("phone", "")).strip()
                need(re.fullmatch(r"[A-Za-z][A-Za-z .'-]{1,39}", n), "Enter your name (letters only)")
                need(re.fullmatch(r"[6-9]\d{9}", ph), "Enter a 10-digit mobile number")
                prev = d["profiles"].get(u, {}); em = str(b.get("email", prev.get("email", ""))).strip()
                lc = str(b.get("loc", prev.get("loc", ""))).strip(); dt = b.get("diet", prev.get("diet", "Any"))
                need(not em or re.fullmatch(r"[^@\s]{1,40}@[^@\s]{1,40}\.[A-Za-z]{2,10}", em), "Enter a valid email or leave it empty")
                need(not lc or re.fullmatch(r"[A-Za-z0-9 ,.\-]{2,60}", lc), "Location: letters, numbers and spaces only")
                need(dt in ("Any", "Veg", "Non-veg"), "Choose a food preference")
                d["profiles"][u] = {"name": n, "phone": ph, "email": em, "loc": lc, "diet": dt}
            elif a == "ann":
                t = str(b.get("v","")).strip()[:140]; need(t, "Empty"); d["ann"] = t
            d["v"] += 1
            db.execute("update s set doc=?", (json.dumps(d),)); db.commit()
            return jsonify(view(d, u))

    @app.post("/api/agent")
    def agent():
        u = user("student")
        if not os.getenv("GROQ_API_KEY"): abort(400, "Set GROQ_API_KEY on the server to enable the assistant")
        hist = [{"role": m["role"], "content": str(m["content"])[:500]} for m in (request.get_json() or {}).get("messages", [])[-8:] if m.get("role") in ("user", "assistant")]
        while hist and hist[0]["role"] != "user": hist.pop(0)
        need(hist and hist[-1]["role"] == "user", "Say something first")
        d = load(); out = {"filters": None, "draft": None}
        def run(name, a):
            price = lambda i: d["prices"][i] or PRICE[i]
            if name == "search_menu":
                out["filters"] = {"query": a.get("query", ""), "category": a.get("category"), "veg": bool(a.get("veg"))}
                q = a.get("query", "").lower()
                hits = [{"id": i, "name": NAMES[i], "price": price(i), "veg": bool(VEG[i]), "restaurant": REST[i], "category": TAG[i], "available": not d["off"].get(str(i))}
                        for i in range(len(NAMES)) if q in f"{NAMES[i]} {REST[i]} {TAG[i]}".lower() and (not a.get("category") or TAG[i] == a["category"])
                        and (not a.get("veg") or VEG[i]) and price(i) <= a.get("max_price", 1e9)]
                return hits[:8]
            try:
                items = [{"i": int(x["id"]), "n": int(x["qty"])} for x in a["items"]]
                if not items or any(not (0 <= x["i"] < len(NAMES)) or not (0 < x["n"] <= 20) or d["off"].get(str(x["i"])) for x in items): return {"error": "Unknown, unavailable or invalid item or quantity"}
                check_slot(a["day"], a["time"], a["location"])
            except (ValueError, KeyError, TypeError) as e: return {"error": str(e)}
            out["draft"] = {"items": items, "day": a["day"], "time": a["time"], "loc": a["location"]}
            return {"ok": True, "total_with_fee": sum(price(x["i"])*x["n"] for x in items) + 20}
        system = (f"You are CampusPulse's food assistant. Now: {datetime.now():%A %Y-%m-%d %H:%M}. Use search_menu to find real items and ids; never guess. "
                  "To pre-order, call propose_order once item, quantity, day, time and location are known; ask ONE short question if something is missing or ambiguous. "
                  "Pre-order windows: breakfast 07:30-10:00, lunch 11:30-14:30, dinner 19:00-21:30, at least 1 hour ahead, until tomorrow's breakfast. "
                  "You can only prepare drafts. Never say an order is placed or paid: the student reviews the draft and chooses payment themselves. Keep replies short.")
        msgs, reply = list(hist), "Sorry, I could not finish that. Try rephrasing."
        try:
            for _ in range(4):
                r = llm(msgs, system, TOOLS); msgs.append({"role": "assistant", "content": r["content"]})
                uses = [c for c in r["content"] if c["type"] == "tool_use"]
                if not uses: reply = " ".join(c["text"] for c in r["content"] if c["type"] == "text"); break
                msgs.append({"role": "user", "content": [{"type": "tool_result", "tool_use_id": c["id"], "content": json.dumps(run(c["name"], c["input"]))} for c in uses]})
        except Exception: abort(400, "The AI assistant is unavailable right now")
        return jsonify(reply=reply, **out)

    @app.get("/api/forecast")
    def forecast():
        user("restaurant","admin")
        slot = request.args.get("slot", "13:30"); need(slot in SLOTS, "Bad slot")
        s, d, wd = SLOTS.index(slot), load(), date.today().weekday()
        pred = model.predict([[i, s, wd] for i in range(len(PRICE))])
        top = max(d["votes"], key=d["votes"].get)
        out = []
        for i, p in enumerate(pred):
            recent = [y for x, y in rows if x[0] == i and x[1] == s][-4:]
            live = sum(x["n"] for o in d["orders"] if o["slot"] == slot and o["status"] != "Rejected" for x in o["items"] if x["i"] == i)
            poll = 2 if CAT[i] == top else 0
            out.append({"i":i, "recent":recent, "model":round(float(p)), "live":live, "poll":poll, "estimate":round(float(p))+live+poll})
        return jsonify(items=out, mae=mae)

    def build_report_csv(d, lo="0000", hi="9999"):
        f = io.StringIO(); w = csv.writer(f); w.writerow(["date","type","group","slot","status","total"])
        for o in d["orders"]:
            if lo <= o["date"] <= hi:
                name = o.get("group", "")
                if name[:1] in "=+-@" and name: name = "'" + name
                w.writerow([o["date"], "group" if name else "individual", name, o["slot"], o["status"], o["total"]])
        return f.getvalue()

    @app.get("/api/health")
    def health():
        db.execute("select 1").fetchone()
        return jsonify(status="ok", s3_enabled=bool(s3_bucket()))

    @app.get("/api/report.csv")
    def report():
        user("admin")
        lo, hi = request.args.get("from") or "0000", request.args.get("to") or "9999"
        body = build_report_csv(load(), lo, hi)
        headers = {}
        if s3_bucket():
            try:
                key = s3_upload_bytes(f"reports/orders-{datetime.now():%Y%m%d-%H%M%S}.csv", body.encode("utf-8"), "text/csv")
                if key:
                    headers["X-S3-Key"] = key
            except Exception:
                pass
        return Response(body, mimetype="text/csv", headers=headers)

    @app.post("/api/backup")
    def backup():
        user("admin")
        if not s3_bucket():
            abort(400, "Set S3_BUCKET on the server to enable S3 backups")
        ts = datetime.now().strftime("%Y%m%d-%H%M%S")
        tmp_path = None
        try:
            with tempfile.NamedTemporaryFile(suffix=".db", delete=False) as tmp:
                tmp_path = tmp.name
            with lock:
                d = load()
                dst = sqlite3.connect(tmp_path)
                try:
                    db.backup(dst)
                finally:
                    dst.close()
            db_bytes = Path(tmp_path).read_bytes()
            csv_bytes = build_report_csv(d).encode("utf-8")
            db_key = s3_upload_bytes(f"backups/campus-{ts}.db", db_bytes, "application/x-sqlite3")
            report_key = s3_upload_bytes(f"reports/orders-{ts}.csv", csv_bytes, "text/csv")
            return jsonify(ok=True, db_key=db_key, report_key=report_key)
        except Exception:
            abort(502, "Failed to upload backup to S3")
        finally:
            if tmp_path:
                Path(tmp_path).unlink(missing_ok=True)

    @app.after_request
    def secure(r):
        r.headers.update({"X-Content-Type-Options": "nosniff", "X-Frame-Options": "DENY", "Referrer-Policy": "no-referrer",
            "Content-Security-Policy": "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline' https://fonts.googleapis.com; font-src https://fonts.gstatic.com; img-src 'self' data:; connect-src 'self'; frame-ancestors 'none'"})
        if request.path.startswith("/api/"): r.headers["Cache-Control"] = "no-store"
        return r

    @app.get("/")
    def index():
        return (ROOT/"campuspulse.html").read_text(encoding="utf-8").replace("</body>", '<script src="/sync.js"></script></body>')

    @app.get("/sync.js")
    def js(): return send_from_directory(ROOT, "sync.js")

    @app.get("/images/<path:p>")
    def images(p):
        parts = Path(p).parts
        if not parts or ".." in parts or Path(p).is_absolute():
            abort(404)
        if s3_bucket():
            try:
                key = f"images/{p.lstrip('/')}"
                data = s3_client().get_object(Bucket=s3_bucket(), Key=key)["Body"].read()
                mime = mimetypes.guess_type(p)[0] or "application/octet-stream"
                return Response(data, mimetype=mime, headers={"Cache-Control": "public, max-age=3600"})
            except Exception:
                pass
        return send_from_directory(ROOT/"images", p)
    return app

if __name__ == "__main__":
    load_env()
    host = os.getenv("HOST", "127.0.0.1")
    if host != "127.0.0.1" and not os.getenv("DEMO_PASSWORD"):
        raise SystemExit("Set DEMO_PASSWORD before exposing the server.")
    create_app().run(host=host, port=5000)
