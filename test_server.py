import pytest
from server import create_app

@pytest.fixture
def env(tmp_path):
    c = create_app(tmp_path/"t.db", "x").test_client()
    def head(u): return {"Authorization": "Bearer " + c.post("/api/login", json={"user":u,"password":"x"}).json["token"]}
    h = {u: head(u) for u in ("student1","student2","restaurant","biryani","slice","admin")}
    return c, lambda u, a, **b: c.post("/api/"+a, json=b, headers=h[u]), h

def test_auth_and_roles(env):
    c, post, _ = env
    assert c.get("/api/state").status_code == 401
    assert post("student1","ann",v="x").status_code == 403

def test_group_flow_across_users(env):
    c, post, h = env
    code = post("student1","create",slot="13:30").json["group"]["code"]
    post("student2","join",code=code)
    for _ in range(2): post("student1","gadd",v=2)
    post("student2","gadd",v=2)
    assert post("student2","lock").status_code == 400
    post("student1","lock"); post("student1","place")
    o = c.get("/api/state", headers=h["biryani"]).json["orders"][0]
    assert o["total"] == 450
    assert c.get("/api/state", headers=h["student1"]).json["orders"][0]["total"] == 450 - 45 + 40
    assert post("biryani","st",v="0:Ready").status_code == 400
    post("biryani","st",v="0:Accepted")
    assert c.get("/api/state", headers=h["student2"]).json["orders"][0]["status"] == "Accepted"

def test_vote_once_and_forecast(env):
    c, post, h = env
    assert post("student1","vote",v="Meals").status_code == 200
    assert post("student1","vote",v="Meals").json["vote"] is None
    assert len(c.get("/api/forecast", headers=h["restaurant"]).json["items"]) == 16
    assert c.get("/api/report.csv", headers=h["admin"]).status_code == 200

def test_preorder_rules(env):
    c, post, _ = env
    ok = dict(items=[{"i":3,"n":2}], day="tomorrow", time="08:30", loc="Hostel B", pay="UPI")
    assert post("student1","preorder",**ok).status_code == 200
    assert post("student1","preorder",**{**ok,"time":"15:00"}).status_code == 400
    assert post("student1","preorder",**{**ok,"time":"09:30","pay":"Bitcoin"}).status_code == 400
    assert post("student1","preorder",**{**ok,"loc":"<script>"}).status_code == 400
    assert post("restaurant","preorder",**ok).status_code == 403

def test_agent_drafts_but_never_places(env, monkeypatch):
    import server
    c, post, h = env
    assert post("student1","agent",messages=[{"role":"user","content":"hi"}]).status_code == 400
    monkeypatch.setenv("GROQ_API_KEY", "k")
    calls = []
    def fake(msgs, system, tools):
        calls.append(1)
        if len(calls) == 1:
            return {"content":[{"type":"tool_use","id":"t","name":"propose_order","input":{"items":[{"id":3,"qty":2}],"day":"tomorrow","time":"08:30","location":"Hostel B"}}]}
        return {"content":[{"type":"text","text":"Draft ready."}]}
    monkeypatch.setattr(server, "llm", fake)
    j = post("student1","agent",messages=[{"role":"user","content":"order dosa"}]).json
    assert j["draft"]["items"] == [{"i":3,"n":2}] and j["reply"] == "Draft ready."
    assert c.get("/api/state", headers=h["student1"]).json["orders"] == []

def test_profile_and_restaurant_sees_customer(env):
    c, post, h = env
    assert post("student2","profile",name="Diya",phone="12345").status_code == 400
    assert post("student2","profile",name="Diya R",phone="9123456789").status_code == 200
    post("student2","order",slot="13:30",pay="UPI",items=[{"i":3,"n":1},{"i":6,"n":1}])
    mine = c.get("/api/state", headers=h["restaurant"]).json["orders"]
    assert mine[0]["cust"]["phone"] == "9123456789" and mine[0]["cust"]["name"] == "Diya R" and [x["i"] for x in mine[0]["items"]] == [3]
    assert c.get("/api/state", headers=h["biryani"]).json["orders"] == []
    assert post("biryani","st",v="0:Accepted").status_code == 400
    assert [x["i"] for x in c.get("/api/state", headers=h["slice"]).json["orders"][0]["items"]] == [6]

def test_delete_group_and_mealpass_toggle(env):
    c, post, h = env
    code = post("student1","create",slot="13:30",title="T").json["group"]["code"]
    post("student2","join",code=code)
    assert post("student2","delete").status_code == 400
    assert post("student1","delete").json["group"] is None
    j = post("student1","buy",v="Weekly",pay="UPI").json["plan"]; assert j["left"] == 6 and j["active"]
    assert post("student1","plan",v="Weekly").json["plan"]["active"] is False

def test_register_and_lockout(env):
    c, post, h = env
    u = {"user":"newbie","password":"longpass1","name":"New Bie","phone":"9876543210"}
    assert c.post("/api/register", json=u).json["role"] == "student"
    assert c.post("/api/register", json=u).status_code == 400
    assert c.post("/api/register", json={**u,"user":"x2","password":"short"}).status_code == 400
    for _ in range(5): c.post("/api/login", json={"user":"student1","password":"bad"})
    assert c.post("/api/login", json={"user":"student1","password":"x"}).status_code == 429

def test_isolation_logout_and_password(env):
    c, post, h = env
    post("student1","create",slot="13:30",title="Mine"); post("student1","order",slot="13:30",pay="UPI",items=[{"i":0,"n":1}])
    s2 = c.get("/api/state", headers=h["student2"]).json
    assert s2["group"] is None and s2["orders"] == []
    assert post("student2","st",v="0:Accepted").status_code == 403
    assert c.get("/").headers["X-Frame-Options"] == "DENY"
    assert c.post("/api/password", json={"old":"x","new":"newpass123"}, headers=h["student1"]).status_code == 200
    assert c.post("/api/login", json={"user":"student1","password":"x"}).status_code == 401
    assert c.post("/api/login", json={"user":"student1","password":"newpass123"}).status_code == 200
    assert c.post("/api/logout", headers=h["student2"]).status_code == 200
    assert c.get("/api/state", headers=h["student2"]).status_code == 401

def test_coupon_otp_and_pass(env):
    c, post, h = env
    order = lambda u, **k: post(u,"order",slot="13:30",items=[{"i":0,"n":2}],**{"pay":"UPI",**k})
    assert order("student1", coupon="SAVE10").status_code == 400
    assert order("student1").status_code == 200
    s = c.get("/api/state", headers=h["student1"]).json
    assert len(s["orders"][0]["otp"]) == 4 and s["ocount"] == 1 and s["coupons"][0]["earned"]
    assert order("student1", coupon="SAVE10").status_code == 200
    assert c.get("/api/state", headers=h["student1"]).json["orders"][1]["total"] == 190
    assert order("student1", coupon="SAVE10").status_code == 400
    code = s["orders"][0]["otp"]
    for st in ("Accepted","Preparing","Ready"): post("restaurant","st",v=f"0:{st}")
    assert post("restaurant","st",v="0:Completed",code="x"+code).status_code == 400
    assert post("restaurant","st",v="0:Completed",code=code).status_code == 200
    assert "otp" not in c.get("/api/state", headers=h["restaurant"]).json["orders"][0]
    post("student2","buy",v="Daily",pay="UPI")
    assert order("student2", pay="MealPass").status_code == 200
    assert order("student2", pay="MealPass").status_code == 400

def test_coupons_reset_every_month(env):
    import server
    from datetime import date
    d = {"orders": [{"by": "u", "date": "2026-11-20"}, {"by": "u", "date": "2026-11-21"}, {"by": "u", "date": "2026-12-02"}],
         "used": {"u": ["2026-11:SAVE10", "SAVE25"]}}
    n, cl = server.coupon_list(d, "u", date(2026, 11, 25))
    assert n == 2 and cl[0]["earned"] and cl[0]["used"] and not cl[1]["earned"]
    n, cl = server.coupon_list(d, "u", date(2026, 12, 5))
    assert n == 1 and cl[0]["earned"] and not cl[0]["used"]
    n, cl = server.coupon_list(d, "u", date(2027, 1, 1))
    assert n == 0 and not any(c["earned"] for c in cl)
    assert server.next_reset(date(2026, 12, 17)) == date(2027, 1, 1)

def test_order_right_away_without_slot(env):
    c, post, h = env
    assert post("student1", "order", slot="Right away", pay="UPI", items=[{"i": 0, "n": 1}]).status_code == 200
    assert post("student1", "order", slot="whenever", pay="UPI", items=[{"i": 0, "n": 1}]).status_code == 400
    assert post("student1", "create", slot="Right away", title="Now").status_code == 200
    s = c.get("/api/state", headers=h["student1"]).json
    assert s["orders"][0]["slot"] == "Right away" and s["cmonth"] and s["creset"].startswith("1 ")

def test_groq_adapter_translates_tool_calls(monkeypatch):
    import server, io, json, os
    monkeypatch.setenv("GROQ_API_KEY", "k"); seen = {}
    def fake_open(req, timeout):
        seen["body"] = json.loads(req.data); seen["auth"] = req.get_header("Authorization")
        return io.BytesIO(json.dumps({"choices": [{"message": {"content": None, "tool_calls": [{"id": "c1", "type": "function", "function": {"name": "search_menu", "arguments": "{\"query\": \"dosa\"}"}}]}}]}).encode())
    monkeypatch.setattr(server.urllib.request, "urlopen", fake_open)
    r = server.llm([{"role": "user", "content": "dosa?"}], "sys", server.TOOLS)
    assert r["content"] == [{"type": "tool_use", "id": "c1", "name": "search_menu", "input": {"query": "dosa"}}]
    assert seen["auth"] == "Bearer k" and seen["body"]["messages"][0]["role"] == "system" and seen["body"]["tools"][0]["type"] == "function"
    again = [{"role": "user", "content": "dosa?"}, {"role": "assistant", "content": r["content"]}, {"role": "user", "content": [{"type": "tool_result", "tool_use_id": "c1", "content": "[]"}]}]
    server.llm(again, "sys", server.TOOLS)
    roles = [m["role"] for m in seen["body"]["messages"]]
    assert roles == ["system", "user", "assistant", "tool"] and seen["body"]["messages"][2]["tool_calls"][0]["id"] == "c1"

def test_health_endpoint(env):
    c, _, _ = env
    r = c.get("/api/health")
    assert r.status_code == 200 and r.json == {"status": "ok", "s3_enabled": False}

def test_images_served_from_s3_and_local_fallback(env, monkeypatch):
    import io, server
    c, _, _ = env
    monkeypatch.setenv("S3_BUCKET", "campuspulse-test-bucket")
    calls = []
    class FakeS3:
        def get_object(self, Bucket, Key):
            calls.append((Bucket, Key))
            if Key == "images/menu/pizza.jpg":
                return {"Body": io.BytesIO(b"fake-s3-jpg")}
            raise KeyError("NoSuchKey")
    monkeypatch.setattr(server, "s3_client", lambda: FakeS3())
    r = c.get("/images/menu/pizza.jpg")
    assert r.status_code == 200 and r.data == b"fake-s3-jpg" and r.mimetype == "image/jpeg"
    assert calls == [("campuspulse-test-bucket", "images/menu/pizza.jpg")]
    r_fb = c.get("/images/menu/gulab-jamun.svg")
    assert r_fb.status_code == 200 and b"<svg" in r_fb.data
    assert c.get("/images/../server.py").status_code == 404

def test_report_csv_archives_to_s3_when_configured(env, monkeypatch):
    import server
    c, post, h = env
    post("student1", "order", slot="13:30", pay="UPI", items=[{"i": 0, "n": 1}])
    monkeypatch.setenv("S3_BUCKET", "campuspulse-test-bucket")
    uploads = []
    class FakeS3:
        def put_object(self, Bucket, Key, Body, ContentType):
            uploads.append((Bucket, Key, Body, ContentType))
    monkeypatch.setattr(server, "s3_client", lambda: FakeS3())
    r = c.get("/api/report.csv", headers=h["admin"])
    assert r.status_code == 200 and b"date,type,group,slot,status,total" in r.data
    assert len(uploads) == 1
    assert uploads[0][0] == "campuspulse-test-bucket"
    assert uploads[0][1].startswith("reports/orders-") and uploads[0][1].endswith(".csv")
    assert uploads[0][3] == "text/csv"
    assert r.headers["X-S3-Key"] == uploads[0][1]

def test_admin_backup_to_s3_uses_safe_sqlite_backup(env, monkeypatch):
    import server
    c, post, _ = env
    assert post("student1", "backup").status_code == 403
    assert post("admin", "backup").status_code == 400
    monkeypatch.setenv("S3_BUCKET", "campuspulse-test-bucket")
    uploads = []
    class FakeS3:
        def put_object(self, Bucket, Key, Body, ContentType):
            uploads.append((Bucket, Key, Body, ContentType))
    monkeypatch.setattr(server, "s3_client", lambda: FakeS3())
    r = post("admin", "backup")
    assert r.status_code == 200 and r.json["ok"] is True
    assert len(uploads) == 2
    db_up, csv_up = uploads
    assert db_up[1].startswith("backups/campus-") and db_up[1].endswith(".db")
    assert db_up[2].startswith(b"SQLite format 3\x00")
    assert csv_up[1].startswith("reports/orders-") and csv_up[1].endswith(".csv")
    assert r.json["db_key"] == db_up[1] and r.json["report_key"] == csv_up[1]
