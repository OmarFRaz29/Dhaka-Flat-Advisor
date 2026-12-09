/* Dhaka Flat Advisor: plain JavaScript single-page app (no build step, no Node needed).
   Talks to the FastAPI backend under /api/v1. Every piece of user/LLM text is inserted with textContent (XSS safe). */
"use strict";

const API = "/api/v1";
const PAGE_SIZE = 12;
const state = { token: localStorage.getItem("fa_token"), user: null, view: "flats", locations: [] };

/* ---------------- helpers ---------------- */
function h(tag, attrs, ...kids) {
  const el = document.createElement(tag);
  let pendingValue;
  for (const [k, v] of Object.entries(attrs || {})) {
    if (v === null || v === undefined || v === false) continue;
    if (k === "class") el.className = v;
    else if (k === "value") pendingValue = v;               // select er value option boshar pore set korte hoy
    else if (k.startsWith("on") && typeof v === "function") el.addEventListener(k.slice(2), v);
    else el.setAttribute(k, v === true ? "" : v);
  }
  for (const kid of kids.flat(Infinity)) {
    if (kid === null || kid === undefined || kid === false) continue;
    el.append(kid.nodeType ? kid : document.createTextNode(String(kid)));
  }
  if (pendingValue !== undefined) el.value = pendingValue;
  return el;
}
const $ = (sel, root = document) => root.querySelector(sel);

function fmtBdt(n) {
  n = Number(n);
  if (n >= 1e7) return (n / 1e7).toFixed(2).replace(/\.?0+$/, "") + " crore";
  if (n >= 1e5) return (n / 1e5).toFixed(1).replace(/\.0$/, "") + " lakh";
  return n.toLocaleString("en-US");
}
const taka = (n) => "৳" + fmtBdt(n);

function toast(message, kind = "") {
  const t = h("div", { class: "toast " + kind }, message);
  $("#toasts").append(t);
  setTimeout(() => t.remove(), 4200);
}

function hueOf(text) {
  let x = 0;
  for (const c of text) x = (x * 31 + c.charCodeAt(0)) % 360;
  return x;
}

async function api(path, { method = "GET", body, form } = {}) {
  const headers = {};
  if (state.token) headers.Authorization = "Bearer " + state.token;
  let payload;
  if (form) { headers["Content-Type"] = "application/x-www-form-urlencoded"; payload = new URLSearchParams(form).toString(); }
  else if (body !== undefined) { headers["Content-Type"] = "application/json"; payload = JSON.stringify(body); }
  const res = await fetch(API + path, { method, headers, body: payload });
  if (res.status === 204) return null;
  let data = null;
  try { data = await res.json(); } catch (_) { /* body nai */ }
  if (!res.ok) {
    if (res.status === 401 && state.token) { logout(); }
    const err = new Error((data && data.error && data.error.message) || "Request failed (" + res.status + ")");
    err.status = res.status;
    throw err;
  }
  return data;
}

function setTheme(theme) {
  document.documentElement.dataset.theme = theme;
  localStorage.setItem("fa_theme", theme);
}
setTheme(localStorage.getItem("fa_theme") || (window.matchMedia && window.matchMedia("(prefers-color-scheme: dark)").matches ? "dark" : "light"));

function logout() {
  state.token = null; state.user = null; state.view = "flats";
  localStorage.removeItem("fa_token");
  renderAuth();
}

/* ---------------- auth screen ---------------- */
function renderAuth() {
  const root = $("#app");
  root.replaceChildren();
  let mode = "login";
  const err = h("div", { class: "error-text", id: "auth-error" });
  const email = h("input", { type: "email", id: "auth-email", required: true, autocomplete: "email", placeholder: "you@example.com" });
  const password = h("input", { type: "password", id: "auth-password", required: true, minlength: 8, maxlength: 72, autocomplete: "current-password", placeholder: "min 8 characters" });
  const name = h("input", { type: "text", id: "auth-name", maxlength: 120, placeholder: "Your name (optional)" });
  const nameField = h("label", { class: "hidden", id: "name-field" }, "Full name", name);
  const submit = h("button", { class: "btn", type: "submit" }, "Log in");
  const tabLogin = h("button", { type: "button", class: "active", onclick: () => switchMode("login") }, "Log in");
  const tabReg = h("button", { type: "button", onclick: () => switchMode("register") }, "Create account");

  function switchMode(m) {
    mode = m;
    tabLogin.classList.toggle("active", m === "login");
    tabReg.classList.toggle("active", m === "register");
    nameField.classList.toggle("hidden", m === "login");
    submit.textContent = m === "login" ? "Log in" : "Create account";
    password.autocomplete = m === "login" ? "current-password" : "new-password";
    err.textContent = "";
  }

  const form = h("form", { class: "stack", id: "auth-form", onsubmit: async (e) => {
    e.preventDefault();
    err.textContent = ""; submit.disabled = true;
    try {
      if (mode === "register") {
        await api("/auth/register", { method: "POST", body: { email: email.value.trim(), password: password.value, full_name: name.value.trim() || null } });
      }
      const tok = await api("/auth/login", { method: "POST", form: { username: email.value.trim(), password: password.value } });
      state.token = tok.access_token; localStorage.setItem("fa_token", tok.access_token);
      state.user = await api("/auth/me");
      renderShell();
    } catch (ex) { err.textContent = ex.message; }
    finally { submit.disabled = false; }
  } }, nameField, h("label", null, "Email", email), h("label", null, "Password", password), err, submit);

  root.append(h("div", { class: "auth-wrap" }, h("div", { class: "auth-card" },
    h("div", { class: "brand" }, h("div", { class: "logo" }, "🏢"), "Dhaka Flat Advisor"),
    h("p", { class: "muted" }, "Search flats, check a fair price and ask the buying-guide assistant."),
    h("div", { class: "tabs" }, tabLogin, tabReg), form)));
}

/* ---------------- app shell ---------------- */
const VIEWS = {
  flats: { label: "🏠 Flats", render: viewFlats },
  price: { label: "💰 Price check", render: viewPrice },
  chat: { label: "🤖 Assistant", render: viewChat },
  admin: { label: "🛠 Admin", render: viewAdmin, adminOnly: true },
};

async function renderShell() {
  const root = $("#app");
  root.replaceChildren();
  try { state.locations = await api("/flats/meta/locations"); } catch (_) { state.locations = []; }
  const nav = h("div", { class: "nav" });
  const main = h("main", { id: "view" });
  function show(view) {
    state.view = view;
    for (const b of nav.children) b.classList.toggle("active", b.dataset.view === view);
    main.replaceChildren();
    VIEWS[view].render(main);
  }
  for (const [key, v] of Object.entries(VIEWS)) {
    if (v.adminOnly && state.user.role !== "admin") continue;
    nav.append(h("button", { "data-view": key, onclick: () => show(key) }, v.label));
  }
  root.append(
    h("header", { class: "topbar" }, h("div", { class: "topbar-inner" },
      h("div", { class: "brand" }, h("div", { class: "logo" }, "🏢"), "Flat Advisor"), nav,
      h("div", { class: "userbox" },
        h("span", { id: "user-email" }, state.user.full_name || state.user.email),
        h("span", { class: "badge " + (state.user.role === "admin" ? "admin" : "") }, state.user.role),
        h("button", { class: "btn secondary small", title: "Light / dark", onclick: () => setTheme(document.documentElement.dataset.theme === "dark" ? "light" : "dark") }, "🌓"),
        h("button", { class: "btn secondary small", id: "logout", onclick: logout }, "Log out")))),
    main);
  show(VIEWS[state.view] && !(VIEWS[state.view].adminOnly && state.user.role !== "admin") ? state.view : "flats");
}

/* ---------------- flats view ---------------- */
const SORTS = {
  newest: { sort_by: "id", order: "desc", label: "Newest first" },
  price_asc: { sort_by: "price_bdt", order: "asc", label: "Price: low to high" },
  price_desc: { sort_by: "price_bdt", order: "desc", label: "Price: high to low" },
  size_desc: { sort_by: "size_sqft", order: "desc", label: "Size: large to small" },
};

function flatCard(f, onDelete) {
  const hue = hueOf(f.location);
  return h("article", { class: "flat-card" },
    h("div", { class: "flat-top", style: `background: linear-gradient(135deg, hsl(${hue} 70% 45%), hsl(${(hue + 50) % 360} 70% 38%))` },
      h("div", { class: "glyph" }, "🏢"), h("h3", null, f.project_name), h("small", null, f.builder_name + " · " + f.location)),
    h("div", { class: "flat-body" },
      h("div", { class: "price" }, taka(f.price_bdt), " ", h("small", null, "৳" + f.price_per_sqft.toLocaleString("en-US") + "/sqft")),
      h("div", { class: "chips" },
        h("span", { class: "chip" }, f.size_sqft + " sqft"), h("span", { class: "chip" }, f.bedrooms + " bed"),
        h("span", { class: "chip" }, f.bathrooms + " bath"), h("span", { class: "chip" }, "Floor " + f.floor),
        h("span", { class: "chip" }, f.facing + " facing"), f.lift && h("span", { class: "chip" }, "Lift"), f.parking && h("span", { class: "chip" }, "Parking")),
      h("div", { class: "chips" },
        h("span", { class: "badge " + (f.status === "Complete" ? "ok" : "info") }, f.status),
        h("span", { class: "badge" }, "Handover " + f.handover_year)),
      onDelete && h("button", { class: "btn danger small", onclick: () => onDelete(f) }, "Delete")));
}

function viewFlats(root) {
  let page = 0, mode = "grid", total = 0, mapObj = null;
  const isAdmin = state.user.role === "admin";
  const f = {
    location: h("select", { id: "f-location" }, h("option", { value: "" }, "All areas"), state.locations.map((l) => h("option", { value: l }, l))),
    bedrooms: h("select", { id: "f-bedrooms" }, h("option", { value: "" }, "Any"), [2, 3, 4, 5].map((n) => h("option", { value: n }, n + " bed"))),
    status: h("select", { id: "f-status" }, h("option", { value: "" }, "Any"), h("option", { value: "Complete" }, "Complete"), h("option", { value: "Under Construction" }, "Under Construction")),
    minSize: h("input", { type: "number", id: "f-minsize", min: 0, placeholder: "1250" }),
    maxSize: h("input", { type: "number", id: "f-maxsize", min: 0, placeholder: "2850" }),
    maxPrice: h("input", { type: "number", id: "f-maxprice", min: 0, step: 5, placeholder: "e.g. 150" }),
    sort: h("select", { id: "f-sort" }, Object.entries(SORTS).map(([k, s]) => h("option", { value: k }, s.label))),
  };
  const results = h("div", { id: "results" });
  const pager = h("div", { class: "pager" });
  const summary = h("div", { class: "muted", id: "summary" });
  const viewBtn = h("button", { class: "btn secondary small", id: "toggle-map", onclick: () => { mode = mode === "grid" ? "map" : "grid"; viewBtn.textContent = mode === "grid" ? "🗺 Map view" : "▦ Card view"; load(); } }, "🗺 Map view");

  function query(limit, skip) {
    const p = new URLSearchParams();
    const add = (k, v) => { if (v !== "" && v !== null && v !== undefined) p.set(k, v); };
    add("location", f.location.value); add("bedrooms", f.bedrooms.value); add("status", f.status.value);
    add("min_size", f.minSize.value); add("max_size", f.maxSize.value);
    if (f.maxPrice.value) add("max_price", Math.round(Number(f.maxPrice.value) * 100000));   // lakh -> BDT
    const s = SORTS[f.sort.value]; add("sort_by", s.sort_by); add("order", s.order);
    add("limit", limit); add("skip", skip);
    return p.toString();
  }

  async function remove(flat) {
    if (!confirm("Delete " + flat.project_name + "?")) return;
    try { await api("/flats/" + flat.id, { method: "DELETE" }); toast("Flat deleted", "ok"); load(); } catch (ex) { toast(ex.message, "error"); }
  }

  async function load() {
    results.replaceChildren(h("div", { class: "grid" }, [1, 2, 3].map(() => h("div", { class: "skeleton" }))));
    try {
      const limit = mode === "map" ? 100 : PAGE_SIZE;
      const data = await api("/flats?" + query(limit, mode === "map" ? 0 : page * PAGE_SIZE));
      total = data.total;
      summary.textContent = total + " flat" + (total === 1 ? "" : "s") + " found" + (mode === "map" && total > 100 ? " (showing first 100 on the map)" : "");
      results.replaceChildren();
      if (!data.items.length) {
        results.append(h("div", { class: "empty" }, h("h3", null, "No flats match"), "Try a wider size range, a higher budget or another area."));
      } else if (mode === "map") {
        drawMap(data.items);
      } else {
        results.append(h("div", { class: "grid" }, data.items.map((x) => flatCard(x, isAdmin ? remove : null))));
      }
      pager.replaceChildren();
      if (mode === "grid" && total > PAGE_SIZE) {
        const pages = Math.ceil(total / PAGE_SIZE);
        pager.append(
          h("button", { class: "btn secondary small", id: "prev", disabled: page === 0, onclick: () => { page--; load(); } }, "← Prev"),
          h("span", { class: "muted" }, "Page " + (page + 1) + " of " + pages),
          h("button", { class: "btn secondary small", id: "next", disabled: page + 1 >= pages, onclick: () => { page++; load(); } }, "Next →"));
      }
    } catch (ex) { results.replaceChildren(h("div", { class: "empty" }, ex.message)); }
  }

  function drawMap(items) {
    if (!window.L) { results.append(h("div", { class: "empty" }, "The map library could not load (check your internet connection).")); return; }
    const el = h("div", { id: "map" });
    results.append(el);
    if (mapObj) { mapObj.remove(); mapObj = null; }
    mapObj = L.map(el).setView([23.78, 90.4], 11);
    L.tileLayer("https://tile.openstreetmap.org/{z}/{x}/{y}.png", { maxZoom: 18, attribution: "© OpenStreetMap contributors" }).addTo(mapObj);
    const pts = [];
    for (const x of items) {
      const m = L.circleMarker([x.latitude, x.longitude], { radius: 8, color: "#4f46e5", fillColor: "hsl(" + hueOf(x.location) + ",70%,50%)", fillOpacity: .85, weight: 2 }).addTo(mapObj);
      const box = h("div", null, h("strong", null, x.project_name), h("br"), x.location + " · " + x.size_sqft + " sqft · " + x.bedrooms + " bed", h("br"), taka(x.price_bdt));
      m.bindPopup(box);
      pts.push([x.latitude, x.longitude]);
    }
    if (pts.length) mapObj.fitBounds(pts, { padding: [30, 30] });
  }

  const apply = (e) => { e.preventDefault(); page = 0; load(); };
  root.append(
    h("section", { class: "hero" }, h("h1", null, "Find a flat in Dhaka"), h("p", null, "Filter 500 sample listings by area, size, bedrooms and budget.")),
    h("form", { class: "panel filters", id: "filters", onsubmit: apply },
      h("label", null, "Area", f.location), h("label", null, "Bedrooms", f.bedrooms), h("label", null, "Status", f.status),
      h("label", null, "Min size (sqft)", f.minSize), h("label", null, "Max size (sqft)", f.maxSize),
      h("label", null, "Max price (lakh)", f.maxPrice), h("label", null, "Sort", f.sort),
      h("button", { class: "btn", type: "submit" }, "Search"),
      h("button", { class: "btn secondary", type: "button", onclick: () => { for (const c of Object.values(f)) if (c !== f.sort) c.value = ""; page = 0; load(); } }, "Reset")),
    h("div", { class: "toolbar" }, summary, h("div", null, viewBtn)), results, pager);
  load();
}

/* ---------------- price check ---------------- */
function viewPrice(root) {
  const out = h("div", { id: "price-result" }, h("div", { class: "panel empty" }, "Enter an area and a size to see a fair price range."));
  const loc = h("select", { id: "p-location", required: true }, state.locations.map((l) => h("option", { value: l }, l)));
  const size = h("input", { type: "number", id: "p-size", min: 300, max: 10000, required: true, value: 1800 });
  const beds = h("input", { type: "number", id: "p-beds", min: 1, max: 10, placeholder: "auto" });
  const floor = h("input", { type: "number", id: "p-floor", min: 0, max: 100, placeholder: "auto" });
  const facing = h("select", { id: "p-facing" }, h("option", { value: "" }, "Auto"), ["South", "North", "East", "West"].map((x) => h("option", { value: x }, x)));
  const status = h("select", { id: "p-status" }, h("option", { value: "" }, "Auto"), h("option", { value: "Complete" }, "Complete"), h("option", { value: "Under Construction" }, "Under Construction"));
  const lift = h("select", { id: "p-lift" }, h("option", { value: "" }, "Auto"), h("option", { value: "true" }, "Yes"), h("option", { value: "false" }, "No"));
  const parking = h("select", { id: "p-parking" }, h("option", { value: "" }, "Auto"), h("option", { value: "true" }, "Yes"), h("option", { value: "false" }, "No"));
  const btn = h("button", { class: "btn full", type: "submit" }, "Estimate price");

  async function submit(e) {
    e.preventDefault(); btn.disabled = true;
    const body = { location: loc.value, size_sqft: Number(size.value) };
    if (beds.value) body.bedrooms = Number(beds.value);
    if (floor.value) body.floor = Number(floor.value);
    if (facing.value) body.facing = facing.value;
    if (status.value) body.status = status.value;
    if (lift.value) body.lift = lift.value === "true";
    if (parking.value) body.parking = parking.value === "true";
    try {
      const r = await api("/predictions/price", { method: "POST", body });
      const similar = await api("/flats?" + new URLSearchParams({ location: r.location, min_size: Math.round(r.size_sqft * 0.85), max_size: Math.round(r.size_sqft * 1.15), sort_by: "price_bdt", limit: 3 }));
      out.replaceChildren(resultCard(r, similar));
    } catch (ex) { out.replaceChildren(h("div", { class: "panel empty" }, ex.message)); }
    finally { btn.disabled = false; }
  }

  function resultCard(r, similar) {
    const span = r.high_bdt - r.low_bdt || 1;
    const pos = (v) => Math.min(96, Math.max(4, 10 + ((v - r.low_bdt) / span) * 80));
    const assumed = Object.entries(r.assumptions || {});
    return h("div", { class: "panel" },
      h("div", { class: "chips" }, h("span", { class: "badge info" }, r.method === "ml_quantile_model" ? "ML model" : "Area average (train the model for a better range)")),
      h("h3", { style: "margin-top:.6rem" }, r.size_sqft + " sqft in " + r.location),
      h("div", { class: "result-big", id: "estimate" }, taka(r.estimate_bdt)),
      h("div", { class: "muted" }, "Likely range " + taka(r.low_bdt) + " to " + taka(r.high_bdt)),
      h("div", { class: "range" },
        h("div", { class: "pin", style: "left:10%" }, h("span", null, taka(r.low_bdt))),
        h("div", { class: "pin est", style: "left:" + pos(r.estimate_bdt) + "%" }, h("span", null, "estimate")),
        h("div", { class: "pin", style: "left:90%" }, h("span", null, taka(r.high_bdt)))),
      assumed.length ? h("p", { class: "muted" }, "Assumed: ", assumed.map(([k, v]) => h("span", { class: "chip", style: "margin-right:.3rem" }, k + " = " + v))) : null,
      h("h3", { style: "margin-top:1.2rem" }, "Similar listings (" + similar.total + ")"),
      similar.items.length ? similar.items.map((x) => h("div", { class: "mini" }, h("span", null, x.project_name + " · " + x.size_sqft + " sqft · " + x.bedrooms + " bed"), h("strong", null, taka(x.price_bdt))))
        : h("div", { class: "muted" }, "No listings in this size range."),
      h("p", { class: "muted", style: "font-size:.8rem;margin-top:1rem" }, r.note));
  }

  root.append(
    h("section", { class: "hero" }, h("h1", null, "Is the price fair?"), h("p", null, "Get a low / estimate / high range for a flat in your area.")),
    h("div", { class: "two-col" },
      h("form", { class: "panel", id: "price-form", onsubmit: submit },
        h("div", { class: "form-grid" },
          h("label", { class: "full" }, "Area", loc), h("label", null, "Size (sqft)", size), h("label", null, "Bedrooms", beds),
          h("label", null, "Floor", floor), h("label", null, "Facing", facing), h("label", null, "Status", status),
          h("label", null, "Lift", lift), h("label", null, "Parking", parking), btn)),
      out));
}

/* ---------------- chat assistant ---------------- */
function viewChat(root) {
  let convId = null, busy = false;
  const log = h("div", { class: "chat-log", id: "chat-log" });
  const input = h("input", { type: "text", id: "chat-input", placeholder: "Ask about flats, prices, documents…", maxlength: 2000, autocomplete: "off" });
  const sendBtn = h("button", { class: "btn", type: "submit" }, "Send");
  const history = h("select", { id: "chat-history", onchange: () => { if (history.value) openConversation(Number(history.value)); } }, h("option", { value: "" }, "Past chats…"));

  function bubble(kind, text, tools) {
    const b = h("div", { class: "msg " + kind }, text);
    for (const t of tools || []) {
      b.append(h("details", { class: "tool" }, h("summary", null, "🔧 used tool: " + t.name),
        h("pre", null, JSON.stringify({ arguments: t.arguments, result: t.result }, null, 2).slice(0, 2500))));
    }
    log.append(b); log.scrollTop = log.scrollHeight;
    return b;
  }
  function welcome() {
    log.replaceChildren();
    bubble("bot", "Hi! I can search flats, estimate a fair price and explain the documents and steps for buying a flat in Dhaka. Try one of the suggestions below.");
  }
  async function send(text) {
    text = text.trim();
    if (!text || busy) return;
    busy = true; sendBtn.disabled = true; input.value = "";
    bubble("user", text);
    const typing = h("div", { class: "msg bot typing" }, h("span"), h("span"), h("span"));
    log.append(typing); log.scrollTop = log.scrollHeight;
    try {
      const r = await api("/chat", { method: "POST", body: { message: text, conversation_id: convId } });
      typing.remove();
      const firstTurn = convId === null;
      convId = r.conversation_id;
      bubble("bot", r.reply, r.tool_calls);
      if (firstTurn) loadHistory();
    } catch (ex) { typing.remove(); bubble("err", ex.message); }
    finally { busy = false; sendBtn.disabled = false; input.focus(); }
  }
  async function loadHistory() {
    try {
      const convs = await api("/chat/conversations");
      history.replaceChildren(h("option", { value: "" }, "Past chats…"), ...convs.map((c) => h("option", { value: c.id }, c.title)));
      if (convId) history.value = String(convId);
    } catch (_) { /* optional */ }
  }
  async function openConversation(id) {
    try {
      const msgs = await api("/chat/conversations/" + id + "/messages");
      convId = id; log.replaceChildren();
      for (const m of msgs) bubble(m.role === "user" ? "user" : "bot", m.content, (m.tool_calls || []).map((t) => ({ name: t.name, arguments: t.arguments, result: { note: "see live chat for the result" } })));
    } catch (ex) { toast(ex.message, "error"); }
  }

  const suggestions = ["Gulshan e 1800 sqft er flat koyta ache?", "3 bedroom flat in Uttara under 1.5 crore", "Price of 1500 sqft in Mirpur", "What documents should I check before buying?", "Hidden costs when buying a flat"];
  root.append(
    h("section", { class: "hero" }, h("h1", null, "Flat assistant"), h("p", null, "Ask in Bangla, English or Banglish. It uses the database, the price model and the buying guide.")),
    h("div", { class: "chat-wrap panel" },
      h("div", { class: "chat-head" }, history, h("button", { class: "btn secondary small", id: "new-chat", onclick: () => { convId = null; history.value = ""; welcome(); } }, "+ New chat")),
      log,
      h("div", { class: "suggest" }, suggestions.map((s) => h("button", { type: "button", onclick: () => send(s) }, s))),
      h("form", { class: "chat-form", id: "chat-form", onsubmit: (e) => { e.preventDefault(); send(input.value); } }, input, sendBtn)));
  welcome(); loadHistory();
}

/* ---------------- admin ---------------- */
function viewAdmin(root) {
  const fields = [
    ["project_name", "Project name", "text", "Test Tower"], ["builder_name", "Builder", "text", "Concord"], ["location", "Area", "text", "Gulshan"],
    ["latitude", "Latitude", "number", 23.79], ["longitude", "Longitude", "number", 90.41], ["handover_year", "Handover year", "number", 2027],
    ["size_sqft", "Size (sqft)", "number", 1800], ["bedrooms", "Bedrooms", "number", 3], ["bathrooms", "Bathrooms", "number", 3],
    ["balconies", "Balconies", "number", 2], ["floor", "Floor", "number", 5], ["price_bdt", "Price (BDT)", "number", 15000000],
  ];
  const inputs = Object.fromEntries(fields.map(([k, , type, v]) => [k, h("input", { type, id: "a-" + k, required: true, value: v, step: type === "number" ? "any" : null })]));
  const status = h("select", { id: "a-status" }, h("option", { value: "Complete" }, "Complete"), h("option", { value: "Under Construction" }, "Under Construction"));
  const facing = h("select", { id: "a-facing" }, ["South", "North", "East", "West"].map((x) => h("option", { value: x }, x)));
  const lift = h("input", { type: "checkbox", id: "a-lift", checked: true });
  const parking = h("input", { type: "checkbox", id: "a-parking", checked: true });

  const flatForm = h("form", { class: "panel", id: "add-flat-form", onsubmit: async (e) => {
    e.preventDefault();
    const body = { status: status.value, facing: facing.value, lift: lift.checked, parking: parking.checked };
    for (const [k, , type] of fields) body[k] = type === "number" ? Number(inputs[k].value) : inputs[k].value.trim();
    try { const r = await api("/flats", { method: "POST", body }); toast("Flat #" + r.id + " created", "ok"); } catch (ex) { toast(ex.message, "error"); }
  } },
    h("h3", null, "Add a flat"),
    h("div", { class: "form-grid" }, fields.map(([k, label]) => h("label", null, label, inputs[k])),
      h("label", null, "Status", status), h("label", null, "Facing", facing),
      h("label", { class: "check" }, lift, "Lift"), h("label", { class: "check" }, parking, "Parking"),
      h("button", { class: "btn full", type: "submit" }, "Create flat")));

  const src = h("input", { type: "text", id: "k-source", required: true, placeholder: "my-guide.md" });
  const title = h("input", { type: "text", id: "k-title", required: true, placeholder: "Title" });
  const text = h("textarea", { id: "k-text", rows: 8, required: true, minlength: 20, placeholder: "Paste buying-guide text. It will be chunked, embedded and stored for the assistant (RAG)." });
  const kForm = h("form", { class: "panel stack", id: "ingest-form", onsubmit: async (e) => {
    e.preventDefault();
    try { const r = await api("/knowledge/ingest", { method: "POST", body: { source: src.value.trim(), title: title.value.trim(), text: text.value } }); toast(r.chunks + " chunks stored", "ok"); } catch (ex) { toast(ex.message, "error"); }
  } }, h("h3", null, "Add to the knowledge base (RAG)"), h("label", null, "Source name", src), h("label", null, "Title", title), h("label", null, "Text", text),
    h("button", { class: "btn", type: "submit" }, "Chunk, embed and save"));

  root.append(h("section", { class: "hero" }, h("h1", null, "Admin"), h("p", null, "Only admins can create, edit and delete listings. Delete a flat from the Flats tab.")),
    h("div", { class: "two-col" }, flatForm, kForm));
}

/* ---------------- boot ---------------- */
(async function boot() {
  if (!state.token) return renderAuth();
  try { state.user = await api("/auth/me"); renderShell(); } catch (_) { renderAuth(); }
})();
