(() => {
let chat = [], pending = null, activeRest = null, poller = null, pendingNav = null;
const PRE = {day: "today", meal: "Lunch"}, WIN = {Breakfast: [450, 600], Lunch: [690, 870], Dinner: [1140, 1290]};
const st = document.createElement("style");
st.textContent = `html{scroll-behavior:smooth;scrollbar-width:none}html::-webkit-scrollbar{display:none}
#app{animation:fi .28s cubic-bezier(.22,1,.36,1)}@keyframes fi{from{opacity:0;transform:translateY(8px)}}
.plates{overflow:hidden;margin:18px 0 6px;mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent);-webkit-mask-image:linear-gradient(90deg,transparent,#000 8%,#000 92%,transparent)}
.track{display:flex;gap:16px;width:max-content;animation:sl 40s linear infinite}.plates:hover .track{animation-play-state:paused}
.pl{width:92px;height:92px;flex:none;border-radius:100%;overflow:hidden;border:3px solid var(--card);box-shadow:0 8px 20px rgba(2,6,12,.14)}
.pl .ph{height:92px;margin:0;border-radius:100%;font-size:11px;padding:4px}
@keyframes sl{to{transform:translateX(-50%)}}@media(prefers-reduced-motion:reduce){.track,#app{animation:none}}
#pbox,#authbox{position:fixed;inset:0;z-index:30;background:rgba(2,6,12,.68);backdrop-filter:blur(8px);display:grid;place-items:center;padding:16px;overflow:auto}
#pbox .c{max-width:460px;width:100%;animation:fi .2s}
#authbox .c{width:min(430px,100%);display:grid;gap:12px;padding:24px;border-radius:24px;box-shadow:0 28px 60px rgba(2,6,12,.42);animation:fi .2s}
#authbox input{width:100%}
.sb{display:inline-flex;align-items:center;gap:10px;background:#fff;color:#02060c;border:1px solid var(--ln);border-radius:14px;padding:4px 14px;width:min(480px,100%);box-shadow:0 6px 18px rgba(2,6,12,.08)}
.sb input{border:0!important;flex:1;min-width:0;width:auto!important;padding:9px 0!important;background:transparent!important;color:#02060c!important;box-shadow:none!important}
.sb input:focus{outline:none}
#aid{position:fixed;right:18px;bottom:calc(18px + env(safe-area-inset-bottom,0px));width:min(400px,calc(100vw - 32px));z-index:25;flex-direction:column;gap:10px;background:var(--card);border:1px solid var(--ln);border-radius:20px;padding:16px;box-shadow:0 22px 50px rgba(2,6,12,.28)}
#amsg{overflow:auto;max-height:38vh;display:grid;gap:8px}
.aim{padding:9px 12px;border-radius:14px;font-size:13px;line-height:1.45;max-width:88%}
.aim.u{justify-self:end;background:var(--o);color:#fff;border-bottom-right-radius:4px}
.aim.a{justify-self:start;background:var(--bg);color:var(--tx);border:1px solid var(--ln);border-bottom-left-radius:4px}
#rk{position:fixed;right:2px;top:0;width:30px;height:72px;pointer-events:auto;cursor:grab;touch-action:none;z-index:15;will-change:transform}
#rt{position:fixed;right:8px;top:8px;bottom:8px;width:16px;z-index:14;cursor:pointer}#rt::before{content:"";position:absolute;left:7px;top:0;bottom:0;width:2px;background:var(--ln)}
#nav button{white-space:nowrap}#rkb{transition:transform .3s}
.demo-chips{display:flex;flex-wrap:wrap;gap:6px}
.demo-chips button{font-size:11.5px;padding:4px 10px;border-radius:999px;background:var(--bg)}
.tn .ph{height:68px;margin:0;border-radius:12px;font-size:10px}
.aib{background:#02060c!important;color:#fff!important;border:1px solid rgba(255,255,255,.16)!important;border-radius:14px!important;padding:8px 14px!important;text-align:left;display:inline-flex;gap:10px;align-items:center;box-shadow:0 10px 24px rgba(2,6,12,.26)}
.aib small{opacity:.8;font-weight:500}
.vn{position:relative;display:inline-flex;background:rgba(255,255,255,.95);border:1px solid var(--ln);border-radius:999px;padding:3px;margin:6px 0;box-shadow:0 6px 16px rgba(2,6,12,.1)}
.vn button{border:0!important;background:none!important;color:#02060c!important;padding:5px 12px!important;position:relative;z-index:1;border-radius:999px!important;font-size:12px;font-weight:800}
.vn .knob{position:absolute;top:3px;bottom:3px;left:3px;width:calc(50% - 3px);background:#ffa700;border-radius:999px;opacity:0;transition:transform .25s,opacity .2s}
.vn[data-pos="1"] .knob{opacity:1}.vn[data-pos="2"] .knob{opacity:1;transform:translateX(100%)}
.otp-pill{display:inline-flex;align-items:center;gap:6px;padding:5px 11px;border-radius:10px;background:rgba(255,82,0,.1);border:1px dashed var(--o);color:var(--o);font-weight:800}
.one-card{background:linear-gradient(135deg,#191410,#2d1f14);color:#fff;border-color:#ff9f1c}
.one-card .m{color:rgba(255,255,255,.76)}`;
document.head.append(st);

let token = null, me = null, role = null, ver = 0, fc_data = [], mae = 0;
const local = document.onclick, localChange = document.onchange;
const api = async (path, body) => {
  const r = await fetch("/api/" + path, {method: body ? "POST" : "GET", headers: {"Content-Type": "application/json", ...(token ? {Authorization: "Bearer " + token} : {})}, body: body && JSON.stringify(body)});
  const j = await r.json().catch(() => ({}));
  if (r.status == 401 && path != "login") { sessionStorage.clear(); location.reload(); }
  if (!r.ok) { say(j.error || "Request refused"); throw 0; }
  return j;
};
const apply = d => { ver = d.v; delete d.v; M.forEach((m, i) => { m.p0 ??= m[2]; m[2] = m.p0; }); Object.assign(S, d); draw(); };
async function loadForecast() {
  if (!token || role == "student") return;
  const j = await api("forecast?slot=" + (S.fs || SL[1])); fc_data = j.items; mae = j.mae; draw();
}
const R0 = restaurant, A0 = admin, S0 = student;
let chatOpen = false, delArm = false, page = "home", guestPage = "home";
const PAGES = [["home", "Home"], ["plan", "Group & budget"], ["extras", "Polls & MealPass"], ["orders", "My orders"], ["cart", "Cart"], ["profile", "Profile"]];
const validPage = h => (role == "student" ? PAGES.map(p => p[0]) : ["home", "profile"]).includes(h) ? h : "home";
const setPage = p => { if (location.hash == "#" + p) { page = p; draw(); } else location.hash = p; };
addEventListener("hashchange", () => { if (!token) return; page = validPage(location.hash.slice(1)); draw(); scrollTo(0, 0); });

const navUI = () => {
  const n = document.getElementById("nav"); if (!n) return;
  const c = Object.values(S.cart || {}).reduce((a, x) => a + x, 0);
  if (!token) {
    n.innerHTML = [
      b("Home", "gpage", "home", `aria-current="${guestPage == "home"}" aria-pressed="${guestPage == "home"}"`),
      b("Restaurants", "jump", "restsec"),
      b("Menu", "jump", "menu"),
      b("How it works", "jump", "how"),
      b(`🛒 Cart (${c})`, "gpage", "cart", `class="nav-r" aria-current="${guestPage == "cart"}" aria-pressed="${guestPage == "cart"}"`),
      b("Sign In", "signin", "", 'class="p"')
    ].join("");
  } else {
    const tab = (k, l, cls = "") => b(l, "pg", k, `${cls ? `class="${cls}" ` : ""}aria-current="${page == k}" aria-pressed="${page == k}"`);
    const uname = E((S.profile?.name || me || "").split(" ")[0]);
    const profBtn = tab("profile", "👤 " + uname);
    const outBtn = b("Logout", "reset", "", 'title="Sign out of ' + E(me || "account") + '"');
    n.innerHTML = role == "student"
      ? PAGES.filter(([k]) => k != "profile").map(([k, l]) => tab(k, k == "cart" ? `🛒 Cart (${c})` : l, k == "cart" ? "nav-r" : "")).join("") + profBtn + outBtn
      : tab("home", "Dashboard") + tab("profile", "👤 " + uname, "nav-r") + outBtn;
  }
  const fcEl = document.getElementById("fcart");
  if (fcEl) {
    const activePg = token ? page : guestPage;
    if (activePg == "cart" || activePg == "profile" || (token && role != "student")) fcEl.innerHTML = "";
  }
};

function renderChat() {
  let d = document.getElementById("aid");
  if (!d) {
    d = document.createElement("div"); d.id = "aid"; d.setAttribute("role", "dialog"); d.setAttribute("aria-label", "CampusPulse AI");
    d.innerHTML = `<div class="row"><div><b>✨ CampusPulse AI</b><div class="m">Smart menu search &amp; pre-order drafts</div></div><button data-a="aiclose" aria-label="Close">✕</button></div>
    <div id="amsg" aria-live="polite"></div><div id="adr"></div>
    <div class="demo-chips"><button data-a="aiprompt" data-v="Veg dishes under ₹90">Veg under ₹90</button><button data-a="aiprompt" data-v="Order 2 masala dosa tomorrow at 08:30 at Hostel B">Pre-order 2 dosa</button></div>
    <div class="row" style="flex-wrap:nowrap"><input id="aq" aria-label="Message" placeholder="Order me 2 masala dosa at 12:40 at Hostel B" style="flex:1;min-width:0"><button class="p" data-a="ai">Send</button></div>`;
    document.body.append(d);
  }
  d.style.display = chatOpen && token && role == "student" ? "flex" : "none";
  document.getElementById("amsg").innerHTML = chat.length
    ? chat.map(m => `<div class="aim ${m.role == "user" ? "u" : "a"}">${E(m.content)}</div>`).join("")
    : `<div class="aim a">Tell me what you’re craving, or say “order me 2 masala dosa tomorrow 08:30 at Hostel B”. I prepare drafts only; you confirm payment yourself.</div>`;
  const box = document.getElementById("amsg"); box.scrollTop = box.scrollHeight;
  document.getElementById("adr").innerHTML = pending && pending.ai
    ? `<div class="c" style="padding:12px;background:var(--bg2)"><div class="m"><b>Ready Draft:</b> ${pending.items.map(x => `${x.n} × ${M[x.i][0]}`).join(", ")} · ${pending.day} ${E(pending.time)} @ ${E(pending.loc)}</div><div style="margin-top:8px">${b("Review and pay →", "paydraft", "", 'class="p" style="width:100%"')}</div></div>`
    : "";
}

orders = staff => grid(S.orders.slice().reverse().map(o => {
  const idx = STEPS.indexOf(o.status), bar = o.status == "Rejected"
    ? '<div class="otrack"><span class="rej"></span></div>'
    : `<div class="otrack">${STEPS.map((_, si) => `<span class="${si <= idx ? "on" : ""}"></span>`).join("")}</div><div class="stage-lbl">${STEPS.map(st => `<span style="${st == o.status ? "color:var(--g);font-weight:800" : ""}">${st}</span>`).join("")}</div>`;
  return card(`<div class="row"><h3>#${o.id + 101} ${o.group ? "Group: " + E(o.group) : o.pre ? "Pre-order" : "Order"}</h3><span class="rate-pill" ${o.status == "Rejected" ? 'style="background:var(--rbg);color:var(--r)"' : ""}>${o.status}</span></div>${bar}
  ${!staff && o.otp && !["Completed", "Rejected"].includes(o.status) ? `<p><span class="otp-pill">🔑 Delivery OTP: ${E(o.otp)}</span></p>` : ""}
  ${o.cust ? `<p class="m">👤 ${E(o.cust.name || "")} · 📞 ${E(o.cust.phone || "")}</p>` : ""}
  <p>${lines(o.items)}</p>
  <p class="m"><b>${R(o.total)}</b> · ${E(o.slot)}${o.pay ? " · " + E(o.pay) : ""}</p>
  ${staff ? `<div class="row" style="justify-content:flex-start">${(NEXT[o.status] || []).map(s => (s == "Completed" ? `<input id="oc${o.id}" inputmode="numeric" maxlength="4" aria-label="Customer delivery code" placeholder="4-digit OTP" style="width:115px"> ` : "") + b(s == "Accepted" ? "Accept" : s == "Rejected" ? "Reject" : "Mark " + s.toLowerCase(), "st", o.id + ":" + s, s == "Rejected" ? "" : 'class="p"')).join("")}</div>` : ""}`);
})) || card("<p class='m'>No orders yet. Place your first order from Home!</p>");

const hero = h => h
  .replace("</section>", "</section>" + plates())
  .replace('<span id="m-vn"></span>', vnHTML())
  .replace('<span id="m-ai"></span>', '<button class="aib" data-a="aiopen" aria-label="Ask CampusPulse AI"><span aria-hidden="true">✨</span><span><b>Ask AI</b><br><small>Order or search by chat</small></span></button>')
  .replace('<h2 id="menu"', (S.group && S.group.people[0] == S.me && ["Collecting", "Ready to place"].includes(S.group.status) ? `<p>${b("🗑 Delete group", "gdel")}</p>` : "") + '<h2 id="menu"');

let qt;
document.addEventListener("input", e => {
  if (e.target.dataset?.f != "q") return;
  clearTimeout(qt);
  qt = setTimeout(() => {
    const p = e.target.selectionStart;
    S.q = e.target.value;
    draw();
    const n = document.querySelector('[data-f="q"]');
    n?.focus();
    n?.setSelectionRange(p, p);
  }, 250);
});

const rk = document.createElement("div"); rk.id = "rk"; rk.setAttribute("role", "scrollbar"); rk.setAttribute("aria-label", "Page scroll"); rk.setAttribute("aria-orientation", "vertical"); rk.setAttribute("aria-valuemin", "0"); rk.setAttribute("aria-valuemax", "100"); rk.tabIndex = 0;
rk.innerHTML = '<svg width="30" height="72" viewBox="0 0 30 72"><g id="rkb" style="transform-origin:15px 28px"><g id="fl" style="transform-origin:15px 44px"><path id="f1" d="M9 44Q15 72 21 44z"/><path id="f2" d="M12 44Q15 62 18 44z"/></g><path d="M15 4Q25 16 23 36V44H7V36Q5 16 15 4z" fill="#fff" stroke="#FF5200" stroke-width="2"/><circle cx="15" cy="22" r="4" fill="#FFA700" stroke="#02060C"/><path d="M7 34L1 46L7 44zM23 34L29 46L23 44z" fill="#FF5200"/></g></svg>';
{
  const rt = document.createElement("div"); rt.id = "rt"; rt.setAttribute("aria-hidden", "true"); document.body.append(rt);
  const seek = y => { const f = Math.min(1, Math.max(0, (y - 44) / (innerHeight - 96))); scrollTo({top: f * (document.documentElement.scrollHeight - innerHeight), behavior: "instant"}); };
  rk.addEventListener("pointerdown", e => { rk.setPointerCapture(e.pointerId); rk.drag = 1; rk.style.cursor = "grabbing"; e.preventDefault(); });
  rk.addEventListener("pointermove", e => { if (rk.drag) seek(e.clientY); });
  rk.addEventListener("pointerup", () => { rk.drag = 0; rk.style.cursor = ""; });
  rt.addEventListener("pointerdown", e => seek(e.clientY));
  rk.addEventListener("keydown", e => { if (e.key == "ArrowDown" || e.key == "ArrowUp") { e.preventDefault(); scrollBy({top: e.key == "ArrowDown" ? 160 : -160, behavior: "instant"}); } });
}
document.body.append(rk);
{
  const calm = matchMedia("(prefers-reduced-motion:reduce)").matches, $r = id => rk.querySelector("#" + id);
  let last = scrollY, lt = performance.now(), sp = 0, dir = -1;
  addEventListener("scroll", () => { const n = performance.now(), dy = scrollY - last; sp = sp * .5 + Math.abs(dy) / Math.max(1, n - lt) * .5; if (dy) dir = Math.sign(dy); last = scrollY; lt = n; }, {passive: true});
  const tick = n => {
    sp *= .94;
    const s = Math.min(1, sp / 2.5), f = calm ? 1 : 1 + Math.sin(n / 1000 * (4 + s * 40)) * .12 * (.3 + s), h = 215 - 207 * s,
      fr = scrollY / Math.max(1, document.documentElement.scrollHeight - innerHeight);
    rk.setAttribute("aria-valuenow", Math.round(fr * 100));
    rk.style.transform = `translateY(${8 + fr * (innerHeight - 96)}px)`;
    $r("rkb").style.transform = `rotate(${dir > 0 ? 180 : 0}deg)`;
    $r("fl").style.transform = `scale(${.85 + s * .5},${(.22 + s * 1.5) * f})`;
    $r("f1").setAttribute("fill", `hsl(${h} 100% ${52 + s * 8}%)`);
    $r("f2").setAttribute("fill", `hsl(200 100% ${65 + s * 25}%)`);
    rk.firstChild.style.filter = `drop-shadow(0 0 ${3 + s * 10}px hsl(${h} 100% 60%))`;
    requestAnimationFrame(tick);
  };
  requestAnimationFrame(tick);
}

restaurant = () => R0().replace(/<h2>Sample prototype forecast[\s\S]*?(?=<h2>Menu availability)/,
  `<h2>ML Demand Forecast (Random Forest)</h2><select data-f="fs" aria-label="Forecast slot">${SL.map(s => `<option ${s == (S.fs || SL[1]) ? "selected" : ""}>${s}</option>`)}</select>
  <div style="overflow-x:auto"><table style="width:100%;text-align:left"><tr><th>Item<th>Recent<th>Model<th>Live orders<th>Poll<th>Estimate</tr>${fc_data.map(x => `<tr><td>${M[x.i][0]}<td>${x.recent.join(", ")}<td>${x.model}<td>${x.live}<td>+${x.poll}<td><b>${x.estimate}</b></tr>`).join("")}</table></div>
  <p class="m">Random forest using item, slot and weekday. Held-out error: ${mae} portions on synthetic data. Live orders and poll are added by rule.</p>`);
admin = () => A0() + `<h2>Order report (CSV) &amp; AWS S3 Backup</h2><div class="c"><div class="row" style="justify-content:flex-start"><input type="date" id="rf" aria-label="From date"> <input type="date" id="rt" aria-label="To date"> <button class="p" data-a="csv">Download CSV</button> <button data-a="s3backup">Backup DB &amp; Report to S3</button></div><p id="s3res" class="m" style="margin:8px 0 0"></p></div>`;

const slots = () => { const [a, b2] = WIN[PRE.meal]; let o = ""; for (let t = a; t <= b2; t += 30) { const h = `${String(Math.floor(t / 60)).padStart(2, "0")}:${String(t % 60).padStart(2, "0")}`; o += `<option>${h}</option>`; } return o; };
const disc = (c, sub, fee) => c.kind == "flat" ? Math.min(c.v, sub) : c.kind == "fee" ? fee : Math.min(sub * c.v / 100, c.cap);
const payBox = () => {
  const p = pending, d = document.createElement("div"); d.id = "pbox"; d.setAttribute("role", "dialog"); d.setAttribute("aria-label", "Payment");
  const pass = S.plan && S.plan.active && S.plan.left > 0 && !p.buy, sub = p.buy ? p.price : p.items.reduce((s, x) => s + M[x.i][2] * x.n, 0), fee = p.buy ? 0 : 20, cps = p.buy ? [] : (S.coupons || []).filter(c => c.earned && !c.used && sub >= c.min);
  d.innerHTML = `<div class="c" style="display:grid;gap:10px"><div class="row"><h3>${p.buy ? "Activate " + E(p.buy) + " MealPass" : "Checkout &amp; Payment"}</h3><button data-a="pcancel" aria-label="Close">✕</button></div>
  ${p.buy ? "" : `<div style="padding:10px;border-radius:12px;background:var(--bg)">${p.items.map(x => `<div class="row"><span>${x.n} × ${M[x.i][0]}</span><b>${R(M[x.i][2] * x.n)}</b></div>`).join("")}<div class="row m" style="margin-top:6px"><span>${p.day ? p.day + " " + E(p.time) + " @ " + E(p.loc) : p.slot == "Right away" ? "⚡ Order right away" : "🕒 Slot " + E(p.slot)}</span><span>Fee ₹20</span></div></div>`}
  ${cps.length ? `<label>Apply loyalty coupon<br><select id="cpn" style="width:100%"><option value="">No coupon</option>${cps.map(c => `<option value="${c.code}">${c.code} · ${E(c.desc)} (−${R(disc(c, sub, fee))})</option>`).join("")}</select></label>` : p.buy ? "" : `<p class="m">Place more orders this month to unlock SAVE10, SAVE25, FREEDEL &amp; LOYAL15.</p>`}
  <p><b>Total ${R(sub + fee)}</b>${fee ? " (incl. ₹20 platform fee)" : ""}, before coupon</p><p class="m">Instant campus checkout · Order confirmation with 4-digit OTP.</p>
  <div class="row" style="justify-content:flex-start">${pass ? `<button class="p" data-a="pay" data-v="MealPass">Use MealPass (${S.plan.left} left)</button>` : ""}${(p.buy ? ["UPI", "Card"] : ["UPI", "Card", "Pay at pickup"]).map(m => `<button ${!pass && m == "UPI" ? 'class="p"' : ""} data-a="pay" data-v="${m}">${m}</button>`).join("")}</div></div>`;
  document.body.append(d);
};

document.addEventListener("keydown", e => {
  if (e.key == "Enter" && e.target.id == "aq") document.querySelector('[data-a="ai"]')?.click();
  if (e.key == "Enter" && e.target.dataset?.f == "q") document.getElementById("menu")?.scrollIntoView();
  if (e.key == "Escape") { document.getElementById("pbox")?.remove(); document.getElementById("authbox")?.remove(); }
});
const plates = () => { const l = M.map((m, i) => i).filter(ok).map(i => `<div class="pl">${img(M[i][0])}</div>`).join(""); return `<div class="plates" aria-hidden="true"><div class="track">${l}${l}</div></div>`; };
const panels = () => `<h2 id="pre">Pre-order for class breaks</h2><div class="c">${["today", "tomorrow"].map(d => b(d[0].toUpperCase() + d.slice(1), "pday", d, `aria-pressed="${PRE.day == d}"`)).join(" ")} ${Object.keys(WIN).map(m => b(m, "pmeal", m, `aria-pressed="${PRE.meal == m}"`)).join(" ")}
<p class="row" style="justify-content:flex-start;margin-top:10px"><select id="pt" aria-label="Time">${slots()}</select> <input id="pl" aria-label="Pickup location" placeholder="Pickup location (e.g. Hostel B)" maxlength="60" value="${E(S.profile?.loc || "")}"> ${b("Review &amp; pay →", "pre", "", 'class="p"')}</p><p class="m">Uses your current cart. Breakfast 07:30–10:00, lunch 11:30–14:30, dinner 19:00–21:30 (≥1h ahead, up to tomorrow’s breakfast).</p></div>`;
const joinCard = () => (S.group ? "" : `<div class="c"><div class="row" style="justify-content:flex-start"><input id="jc" aria-label="Join code" placeholder="Friend’s group code"> <input id="jn" type="hidden"> <button class="p" data-a="join">Join group</button></div></div>`);
const val = i => document.getElementById(i)?.value.trim();

function openAuth(subtitle = "Sign in to place orders, split group bills & track live OTPs.", nextPage = null) {
  if (nextPage) pendingNav = nextPage;
  document.getElementById("authbox")?.remove();
  const box = document.createElement("div"); box.id = "authbox"; box.setAttribute("role", "dialog"); box.setAttribute("aria-label", "Sign in to CampusPulse");
  box.innerHTML = `<div class="c">
    <div class="row"><div class="row" style="justify-content:flex-start"><span class="logo-mark" aria-hidden="true"><svg width="20" height="20" viewBox="0 0 24 24" fill="none"><path d="M12 2C7.58 2 4 5.58 4 10c0 5.5 8 12 8 12s8-6.5 8-12c0-4.42-3.58-8-8-8zm0 11a3 3 0 1 1 0-6 3 3 0 0 1 0 6z" fill="#fff"/></svg></span><div><b class="big">Campus<span style="color:var(--o)">Pulse</span></b><div class="m">${E(subtitle)}</div></div></div><button data-a="authclose" aria-label="Close">✕</button></div>
    <div class="row" style="justify-content:flex-start"><button id="tl" aria-pressed="true">Sign in</button><button id="tr" aria-pressed="false">Create account</button></div>
    <div class="demo-chips"><span class="m" style="align-self:center">Quick sign-in:</span><button type="button" data-du="student1">student1</button><button type="button" data-du="restaurant">restaurant</button><button type="button" data-du="biryani">biryani</button><button type="button" data-du="admin">admin</button></div>
    <div id="rf" style="display:none;gap:10px"><label>Full name<br><input id="rn" maxlength="40" autocomplete="name" placeholder="e.g. Aarav Sharma"></label><label>Mobile number<br><input id="rp" inputmode="numeric" maxlength="10" autocomplete="tel" placeholder="10-digit mobile"></label></div>
    <label>Username<br><input id="lu" autocomplete="username" maxlength="20" placeholder="e.g. student1"></label>
    <label>Password<br><input id="lp" type="password" autocomplete="current-password" maxlength="64" placeholder="Enter password (default: demo123)"></label>
    <p id="le" class="m" role="alert" style="color:var(--r);margin:0"></p>
    <button class="p" id="lb">Sign in</button>
    <p class="m" style="margin:0">New accounts are student accounts. Or close to keep browsing.</p>
  </div>`;
  document.body.append(box);
  const q = i => box.querySelector(i);
  box.querySelectorAll("[data-du]").forEach(btn => btn.onclick = () => { q("#lu").value = btn.dataset.du; q("#lp").focus(); });
  let reg = false;
  const mode = r => { reg = r; q("#rf").style.display = r ? "grid" : "none"; q("#lb").textContent = r ? "Create account" : "Sign in"; q("#tl").setAttribute("aria-pressed", !r); q("#tr").setAttribute("aria-pressed", r); q("#lp").autocomplete = r ? "new-password" : "current-password"; q("#le").textContent = ""; };
  const go = async () => {
    try {
      await enter(await api(reg ? "register" : "login", reg ? {user: val("lu"), password: val("lp"), name: val("rn"), phone: val("rp")} : {user: val("lu"), password: val("lp")}));
    } catch (e) { q("#le").textContent = document.getElementById("msg").textContent; }
  };
  q("#tl").onclick = () => mode(false); q("#tr").onclick = () => mode(true); q("#lb").onclick = go;
  box.addEventListener("keydown", e => { if (e.key == "Enter") go(); });
  q("#lu").focus();
}

async function enter(j) {
  const guestCart = S.cart || {};
  ({token, user: me, role} = j);
  sessionStorage.cpAuth = JSON.stringify(j);
  document.getElementById("authbox")?.remove();
  Object.assign(S, {view: role, me, cart: role == "student" ? guestCart : {}});
  apply(await api("state"));
  if (pendingNav && role == "student") { page = validPage(pendingNav); location.hash = page; pendingNav = null; }
  else { page = validPage(location.hash.slice(1)); }
  if (S.profile?.diet == "Veg") S.veg = true; else { S.veg = false; S.nv = false; }
  draw(); loadForecast(); navUI();
  if (!poller) {
    poller = setInterval(async () => {
      if (!token || /INPUT|SELECT/.test(document.activeElement.tagName)) return;
      const d = await api("state"); if (d.v != ver) { apply(d); loadForecast(); }
    }, 3000);
  }
}

document.onclick = async e => {
  const t = e.target.closest("[data-a]"); if (!t) return;
  const a = t.dataset.a, v = t.dataset.v;
  if (a == "signin") return openAuth("Sign in to order, split bills & track live OTPs.");
  if (a == "authclose") return document.getElementById("authbox")?.remove();
  if (a == "gpage") { guestPage = v; draw(); scrollTo(0, 0); return; }
  if (a == "go") { if (!token) { guestPage = "home"; draw(); scrollTo(0, 0); return; } if (v == "home") { setPage("home"); scrollTo(0, 0); return; } if (v != role) return say("Signed in as " + role + ". Use Sign out to switch."); }
  if (a == "reset") {
    if (!token) { S = seed(); S.view = "student"; guestPage = "home"; draw(); return say("Cart & filters cleared"); }
    try { await api("logout", {}); } catch (e) {} sessionStorage.clear(); return location.reload();
  }
  if (a == "as") return;
  if (a == "rest") return restBox(v);
  if (a == "madd") { S.cart[v] = (S.cart[v] || 0) + 1; draw(); if (activeRest) restBox(activeRest); return say("Added to cart"); }
  if (a == "mdec") { if (!--S.cart[v]) delete S.cart[v]; draw(); if (activeRest) restBox(activeRest); return; }
  if (a == "vn") { S.veg = v == "veg" && !S.veg; S.nv = v == "nv" && !S.nv; return draw(); }
  if (a == "pcancel") { activeRest = null; return document.getElementById("pbox")?.remove(); }

  if (!token) {
    if (a == "cart") { guestPage = "cart"; draw(); scrollTo(0, 0); return; }
    if (a == "jump") {
      if (["grp", "pass", "deals"].includes(v)) return openAuth("Sign in to access Group Orders, MealPass & Surplus Drops.", v == "grp" ? "plan" : "extras");
      if (guestPage != "home") { guestPage = "home"; draw(); }
      setTimeout(() => document.getElementById(v)?.scrollIntoView(), 80);
      return;
    }
    if (a == "how") { if (guestPage != "home") { guestPage = "home"; draw(); } setTimeout(() => document.getElementById("how")?.scrollIntoView(), 80); return; }
    if (a == "cat") { if (guestPage != "home") guestPage = "home"; S.cat = v; S.rest = ""; draw(); return document.getElementById("menu")?.scrollIntoView(); }
    if (["order", "pre"].includes(a)) return openAuth("Sign in to complete your order — your cart items are saved!", "cart");
    if (["create", "join", "gadd", "buy", "claim", "vote", "aiopen", "pg"].includes(a)) {
      const target = a == "pg" ? v : (a == "buy" || a == "claim" || a == "vote") ? "extras" : a == "aiopen" ? "home" : "plan";
      return openAuth("Sign in with a student account to unlock this feature.", target);
    }
    return local(e);
  }

  if (a == "buy") { const x = PASS.find(p => p[0] == v); pending = {buy: v, price: x[1]}; return payBox(); }
  if (a == "order") { const items = Object.entries(S.cart).map(([i, n]) => ({i: +i, n})); if (!items.length) return; pending = {items, slot: S.when == "later" ? val("cs") : "Right away", kind: "order", cart: 1}; return payBox(); }
  if (a == "pg") return setPage(v);
  if (a == "psave") { try { apply(await api("profile", {name: val("pn"), phone: val("pp"), email: val("pe"), loc: val("pk"), diet: val("pd")})); say("Profile saved"); } catch (e) {} return; }
  if (a == "ppw") { try { await api("password", {old: val("po"), new: val("pw")}); say("Password updated"); } catch (e) {} return; }
  if (a == "jump" || a == "cart") {
    const k = a == "cart" ? "cart" : v, pg = {grp: "plan", budget: "home", pass: "extras", deals: "extras", specials: "home", offers: "home", menu: "home", restsec: "home", how: "home", about: "home", mind: "home", cart: "cart"}[k] || "home";
    if (page != pg) setPage(pg);
    setTimeout(() => document.getElementById(k)?.scrollIntoView(), 150);
    return;
  }
  if (a == "aiopen") { chatOpen = true; renderChat(); return document.getElementById("aq").focus(); }
  if (a == "aiclose") { chatOpen = false; return renderChat(); }
  if (a == "aiprompt") { const inp = document.getElementById("aq"); if (inp) { inp.value = v; document.querySelector('[data-a="ai"]')?.click(); } return; }
  if (a == "gdel") { if (!delArm) { delArm = true; setTimeout(() => delArm = false, 4000); return say("Tap Delete group again to confirm"); } delArm = false; try { apply(await api("delete", {})); } catch (e) {} return; }
  if (a == "pday" || a == "pmeal") { PRE[a == "pday" ? "day" : "meal"] = v; return draw(); }
  if (a == "paydraft") return payBox();
  if (a == "pre") { const items = Object.entries(S.cart).map(([i, n]) => ({i: +i, n})); if (!items.length) return say("Add items to your cart first"); if (!val("pl")) return say("Enter a pickup location"); pending = {items, day: PRE.day, time: val("pt"), loc: val("pl"), cart: 1}; return payBox(); }
  if (a == "pay") {
    const p = pending, cp = document.getElementById("cpn")?.value || "";
    document.getElementById("pbox")?.remove();
    try {
      if (p.buy) { apply(await api("buy", {v: p.buy, pay: v})); say("MealPass activated (demo)"); }
      else if (p.kind == "order") { apply(await api("order", {items: p.items, slot: p.slot, pay: v, coupon: cp})); S.cart = {}; say(p.slot == "Right away" ? "Order placed right away!" : "Order scheduled!"); setPage("orders"); }
      else { apply(await api("preorder", {items: p.items, day: p.day, time: p.time, loc: p.loc, pay: v, coupon: cp})); if (p.cart) S.cart = {}; say("Pre-order placed!"); setPage("orders"); }
      pending = null;
    } catch (e) {}
    return draw();
  }
  if (a == "ai") {
    const q = val("aq"); if (!q) return;
    chat.push({role: "user", content: q}); document.getElementById("aq").value = ""; renderChat();
    try {
      const j = await api("agent", {messages: chat});
      chat.push({role: "assistant", content: j.reply});
      if (j.filters) { S.q = j.filters.query || ""; S.cat = j.filters.category || "All"; S.veg = j.filters.veg; if (S.veg) S.nv = false; }
      if (j.draft) pending = {...j.draft, ai: 1};
    } catch (e) { chat.push({role: "assistant", content: "The assistant could not answer that. Check GROQ_API_KEY and try again."}); }
    renderChat(); return draw();
  }
  if (a == "csv") {
    const r = await fetch(`/api/report.csv?from=${val("rf")}&to=${val("rt")}`, {headers: {Authorization: "Bearer " + token}});
    const s3Key = r.headers.get("X-S3-Key");
    const l = document.createElement("a"); l.href = URL.createObjectURL(await r.blob()); l.download = "orders.csv"; l.click();
    if (s3Key) { const el = document.getElementById("s3res"); if (el) el.textContent = "CSV also archived to S3: " + s3Key; }
    return;
  }
  if (a == "s3backup") {
    try {
      const j = await api("backup", {});
      const el = document.getElementById("s3res");
      if (el) el.textContent = `Uploaded to S3: ${j.db_key} & ${j.report_key}`;
      say("Backup uploaded to S3");
    } catch (e) {}
    return;
  }
  const body = {create: () => ({title: val("gt"), slot: val("gs")}), join: () => ({code: val("jc")}),
    order: () => ({slot: val("cs"), items: Object.entries(S.cart).map(([i, n]) => ({i: +i, n}))}),
    list: () => ({i: val("si"), n: val("sn"), p: val("sp")}), ann: () => ({v: val("an")}), st: () => ({v, code: val("oc" + v.split(":")[0])})}[a];
  if (body || ["gadd", "rm", "lock", "place", "new", "st", "vote", "plan", "tog", "claim"].includes(a)) {
    const d = await api(a, body ? body() : {v});
    if (a == "order") { S.cart = {}; say("Demo order scheduled"); }
    apply(d); if (a == "order") setPage("orders"); return loadForecast();
  }
  local(e);
  if (a == "go") loadForecast();
};

document.onchange = async e => {
  if (e.target.dataset.f == "price") return apply(await api("price", {i: e.target.dataset.v, v: e.target.value}));
  localChange(e); if (e.target.dataset.f == "fs") loadForecast();
};

const profilePage = () => {
  const p = S.profile || {}, mine = S.orders || [], spent = mine.reduce((s, o) => s + o.total, 0), st = role == "student";
  return `<div class="g"><div class="c" style="display:grid;gap:10px"><div class="row" style="justify-content:flex-start;flex-wrap:nowrap"><span class="big" style="width:56px;height:56px;border-radius:100%;background:linear-gradient(135deg,var(--o),var(--o2));color:#fff;display:grid;place-items:center">${E((p.name || me || "?")[0].toUpperCase())}</span><div><h3>${E(p.name || "")}</h3><div class="m">@${E(me)} · ${E(role)}</div></div></div>
<label>Name<br><input id="pn" maxlength="40" value="${E(p.name || "")}" style="width:100%"></label><label>Mobile number (required)<br><input id="pp" inputmode="numeric" maxlength="10" value="${E(p.phone || "")}" style="width:100%"></label><label>Email (optional)<br><input id="pe" type="email" maxlength="80" value="${E(p.email || "")}" style="width:100%"></label>
${st ? `<label>Default pickup location<br><input id="pk" maxlength="60" value="${E(p.loc || "")}" style="width:100%"></label><label>Food preference<br><select id="pd" style="width:100%">${["Any", "Veg", "Non-veg"].map(x => `<option ${p.diet == x ? "selected" : ""}>${x}</option>`).join("")}</select></label>` : ""}<button class="p" data-a="psave">Save changes</button></div>
<div class="c" style="display:grid;gap:10px"><h3>Activity &amp; Wallet</h3><p><b>${mine.length}</b> orders · <b>${R(spent)}</b> total spent</p>${st ? `<h3>Loyalty Coupon Wallet</h3><p class="m">${S.ocount || 0} order(s) in ${E(S.cmonth || "this month")} · Resets ${E(S.creset || "next month")}</p><div style="display:grid;gap:8px">${(S.coupons || []).map(c => `<div style="padding:10px 12px;border-radius:12px;background:var(--bg);border:1px solid ${c.earned && !c.used ? "var(--g)" : "var(--ln)"};display:flex;justify-content:space-between;align-items:center;gap:8px"><div><b>${c.code}</b><div class="m">${E(c.desc)}</div></div><span class="rate-pill" style="${c.earned ? (c.used ? "background:var(--ln);color:var(--mu)" : "") : "background:rgba(255,82,0,.1);color:var(--o)"}">${c.earned ? (c.used ? "Used" : "Available") : "After " + c.need + " orders"}</span></div>`).join("")}</div>` : ""}<h3>Security</h3><input id="po" type="password" placeholder="Current password" autocomplete="current-password"><input id="pw" type="password" placeholder="New password (8+ characters)" autocomplete="new-password"><button data-a="ppw">Update password</button><button data-a="reset" style="border-color:var(--r);color:var(--r)">Logout (@${E(me)})</button></div></div>`;
};

const PASS = [["Daily", 99, 1], ["Weekly", 549, 6], ["Monthly", 1999, 24]];
const HOURS = {"Annapurna Mess": [7, 22], "Roll Point": [11, 23], "Biryani Hub": [11, 23.5], "Slice Corner": [10, 23], "Wok Stop": [12, 22], "Sweet Sip": [9, 21]};
const hm = h => `${String(Math.floor(h)).padStart(2, "0")}:${h % 1 ? "30" : "00"}`;

const restBox = n => {
  activeRest = n;
  document.getElementById("pbox")?.remove();
  const [a, z] = HOURS[n], t0 = new Date(), hr = t0.getHours() + t0.getMinutes() / 60, o = hr >= a && hr < z, rm = RMETA[n] || {r: "4.6", off: ""}, d = document.createElement("div");
  d.id = "pbox"; d.setAttribute("role", "dialog"); d.setAttribute("aria-label", n + " menu");
  d.innerHTML = `<div class="c" style="max-height:86vh;overflow:auto;width:min(560px,100%)"><div class="row"><div><h3>${E(n)}</h3><div class="m"><span class="rate-pill">★ ${rm.r}</span> · ${o ? '<b style="color:var(--g)">🟢 Open now</b>' : '<b style="color:var(--r)">🔴 Closed now</b>'} (${hm(a)}–${hm(z)})</div></div><button data-a="pcancel" aria-label="Close">✕</button></div>
  ${rm.off ? `<div class="ann-bar" style="margin:10px 0"><span class="ann-tag">Offer</span><span>${E(rm.off)}</span></div>` : ""}
  <p class="m">${S.veg ? "🟩 Showing veg items only" : S.nv ? "🟥 Showing non-veg items only" : o ? "Pick items to add straight to your cart." : "Closed right now — sign in to pre-order for later."}</p>
  ${M.map((m, i) => i).filter(i => M[i][4] == n && ok(i)).map(i => {
    const qty = S.cart[i] || 0, off = S.off[i];
    const ctrl = off ? `<button disabled>Unavailable</button>` : qty ? `<span class="stepper">${b("−", "mdec", i)}${`<b>${qty}</b>`}${b("+", "madd", i)}</span>` : b("ADD", "madd", i, 'class="add-btn"');
    return `<div class="row" style="flex-wrap:nowrap;padding:10px 0;border-bottom:1px solid var(--ln)"><div class="tn" style="width:76px;flex:none">${img(M[i][0])}</div><div style="flex:1;min-width:0"><div class="row" style="justify-content:flex-start;gap:6px">${M[i][3] ? VEG_SVG : NV_SVG}<b>${M[i][0]}</b></div><div class="m">${META[i].d}</div><b>${R(M[i][2])}</b>${off ? ' <span class="m">· unavailable</span>' : ""}</div>${ctrl}</div>`;
  }).join("")}</div>`;
  document.body.append(d);
};

function vnHTML() {
  const V = '<svg width="15" height="15" viewBox="0 0 18 18" aria-hidden="true"><rect x="1" y="1" width="16" height="16" rx="3" fill="#fff" stroke="#1ba672" stroke-width="2"/><circle cx="9" cy="9" r="4.5" fill="#1ba672"/></svg>';
  const N = '<svg width="15" height="15" viewBox="0 0 18 18" aria-hidden="true"><rect x="1" y="1" width="16" height="16" rx="3" fill="#fff" stroke="#e43b4f" stroke-width="2"/><path d="M9 4l5 9H4z" fill="#e43b4f"/></svg>';
  return `<div class="vn" role="group" aria-label="Food type" data-pos="${S.veg ? 1 : S.nv ? 2 : 0}"><i class="knob"></i><button data-a="vn" data-v="veg" aria-pressed="${!!S.veg}" aria-label="Veg only">${V} Veg</button><button data-a="vn" data-v="nv" aria-pressed="${!!S.nv}" aria-label="Non-veg only">${N} Non-veg</button></div>`;
}

const extras = () => {
  const tot = Object.values(S.votes).reduce((a, c) => a + c, 0) || 1, p = S.plan && S.plan.left > 0 ? S.plan : null;
  return `<h2>Campus poll: what should get an offer?</h2><div class="c">${Object.entries(S.votes).map(([k, v]) => `<button data-a="vote" data-v="${E(k)}" aria-pressed="${S.vote == k}" style="display:block;width:100%;text-align:left;margin-bottom:8px;position:relative;overflow:hidden"><span style="position:absolute;inset:0 auto 0 0;width:${Math.round(v / tot * 100)}%;background:var(--o);opacity:.22;transition:width .4s"></span><span style="position:relative">${E(k)} · <b>${v}</b> votes (${Math.round(v / tot * 100)}%) ${S.vote == k ? "✓ your vote" : ""}</span></button>`).join("")}<p class="m">Tap a bar to vote. Tap again to toggle your vote.</p></div>
<h2 id="pass">👑 Campus MealPass Membership</h2>${p ? `<div class="c one-card" style="margin-bottom:14px"><div class="row"><div><b>Active Plan: ${E(p.name)} MealPass</b><div class="m">${p.left} meal(s) remaining · ${p.active ? "Active at checkout" : "Paused"}</div></div>${b(p.active ? "Pause" : "Activate", "plan", p.name, 'class="p"')}</div></div>` : ""}${grid(PASS.map(([n, pr, a]) => card(`<div class="row"><h3>${n} Plan</h3><b style="font-size:20px;color:var(--o)">${R(pr)}</b></div><p class="m" style="margin:6px 0 10px"><b>${a} meals included</b><br>✓ ₹0 campus delivery &amp; packaging fee<br>✓ Priority class-break slot booking<br>✓ Stackable with monthly coupons</p>${b(p && p.name == n ? "Active Plan ✓" : "Subscribe Now", "buy", n, p ? "disabled" : 'class="p" style="width:100%"')}`, p && p.name == n ? "one-card" : "")))}`;
};

const guestOverview = () => `${infoBlocks()}
<div class="cta-banner"><div><h3 style="font-size:20px;color:#fff">Ready to order on CampusPulse?</h3><p>Sign in or create a free student account to checkout your cart, track live 4-digit delivery OTPs, split group bills, and unlock MealPass.</p></div>${b("Sign In / Create Account →", "signin", "", 'class="p"')}</div>`;

const PGB = {
  plan: ["Campus Split & Savings", "Group Orders & Smart Budget", "Invite hostel friends with a code to unlock 10% off orders ₹400+, or set your max meal budget."],
  extras: ["CampusPulse Membership & Rewards", "Campus Polls, MealPass & Surplus", "Vote for next week’s campus offer, unlock ₹0 delivery with MealPass, or claim discounted surplus boxes."],
  orders: ["Live Order Tracker", "My Orders & Delivery OTPs", "Track Placed → Accepted → Preparing → Ready and share your 4-digit OTP only at pickup."],
  cart: ["Express & Scheduled Checkout", "Your Cart & Pre-Order", "Order right away or schedule a class-break slot with instant UPI, Card, MealPass, or Pay at pickup."],
  profile: ["CampusPulse Account", "Profile, Loyalty Coupons & Security", "Manage your delivery mobile number, default hostel location, diet preference, and monthly coupons."]
};
const pgBanner = pg => {
  const d = PGB[pg]; if (!d) return "";
  return `<div class="pg-banner"><div><span class="pg-kicker">${d[0]}</span><h2 style="margin:4px 0 0;color:#fff">${d[1]}</h2><p>${d[2]}</p></div>${pg != "cart" ? b("← Back to Menu", token ? "pg" : "gpage", "home") : ""}</div>`;
};

const guestHome = ps => {
  const cleanHero = swiggyHero(b("Explore →", "jump", "menu", 'class="p"'), true);
  const bodySections = ps.slice(1).filter(p => sect(p.replace(/<[^>]+>/g, "").trim()) == "home").join("");
  return cleanHero + trustStrip() + plates() + bodySections + guestOverview();
};

const sect = x => /^(Your )?Cart/.test(x) ? "cart" : /^(Campus poll|MealPass)/.test(x) ? "drop" : /^(⚡\s*)?Surplus/.test(x) ? "extras" : /^My orders/.test(x) ? "orders" : /^(Budget planner|Group order)/.test(x) ? "plan" : "home";
student = () => {
  if (token && page == "profile") return pgBanner("profile") + profilePage();
  const activePg = token ? page : guestPage;
  const ps = hero(S0()).split(/(?=<h2)/), h = ps.filter((p, i) => (i ? sect(p.replace(/<[^>]+>/g, "").trim()) : "home") == activePg).join("");
  if (!token) {
    if (guestPage == "cart") {
      const hasItems = Object.keys(S.cart || {}).length > 0;
      return pgBanner("cart") + h + (hasItems ? `<div class="cta-banner"><div><h3>Sign in to complete your order</h3><p>Your ${Object.values(S.cart).reduce((a, x) => a + x, 0)} cart item(s) stay saved when you sign in.</p></div>${b("Sign In to Pay →", "signin", "", 'class="p"')}</div>` : "");
    }
    return guestHome(ps);
  }
  return (page != "home" ? pgBanner(page) : "") + (page == "extras" ? extras() : "") + h + (page == "plan" ? joinCard() : page == "cart" ? panels() : "");
};
{ const R2 = restaurant, A2 = admin; restaurant = () => page == "profile" ? pgBanner("profile") + profilePage() : R2(); admin = () => page == "profile" ? pgBanner("profile") + profilePage() : A2(); }

const d0 = draw;
draw = () => { d0(); navUI(); };

if (sessionStorage.cpAuth) {
  enter(JSON.parse(sessionStorage.cpAuth));
} else {
  S.view = "student";
  draw();
}
})();
