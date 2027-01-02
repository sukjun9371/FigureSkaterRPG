// Figure Skater RPG, web version.
//
// The game rules are the Python package in ../skaterrpg, run in the browser
// with Pyodide. This file only draws screens and plays the 6-button pad; it
// talks to Python through skaterrpg/webapi.py (WebGame) with JSON only.
"use strict";

// Files of the Python package the page loads (kept in sync by tests/test_web.py).
const PY_FILES = [
  "__init__.py", "capability.py", "career.py", "choreography.py", "club.py", "competition.py", "competition_categories.py", "condition.py", "data_loader.py", "day.py", "engine.py", "experience.py",
  "jump_execution.py", "minigame.py", "models.py", "pad.py", "pressure.py", "programs.py", "recruitment.py", "hosts.py", "injuries.py", "judging.py", "layout.py", "records.py", "reputation.py", "rivals.py", "schedule.py", "scoresheet.py", "season_plan.py", "season_programs.py", "spins.py", "scoring.py", "scouting.py", "training.py", "week_events.py", "webapi.py",
  "data/calendar.json", "data/club.json", "data/elements.csv", "data/events.json", "data/injuries.json", "data/milestones.json", "data/names.json", "data/rivals.json", "data/rules.json", "data/week_events.json",
];
const PYODIDE_URL = "https://cdn.jsdelivr.net/pyodide/v0.26.4/full/";
const SAVE_KEY = "figure-skater-rpg.career";
const CHORD_MS = 220;  // both thumbs must land within this window
const LEFT = ["L1", "L2", "L3"], RIGHT = ["R1", "R2", "R3"], ALL = LEFT.concat(RIGHT);
const KEYS = { w: "L1", s: "L2", x: "L3", o: "R1", l: "R2", ".": "R3" };
const ordinal = n => n + (n % 100 > 10 && n % 100 < 14 ? "th" : { 1: "st", 2: "nd", 3: "rd" }[n % 10] || "th");
const OUTCOME_CLASS = { clean: "o-clean", shaky: "o-shaky", "under-rotated": "o-under-rotated", fall: "o-fall" };

const main = document.getElementById("main");
let callPy = null;

// ------------------------------------------------------------------ Python bridge

function api(name, ...args) {
  const reply = JSON.parse(callPy(name, JSON.stringify(args)));
  if (reply.error) throw new Error(`${name}: ${reply.error}\n\n${reply.trace}`);
  return reply.ok;
}

async function boot() {
  const step = (text, f) => {
    document.getElementById("loading-text").textContent = text;
    document.getElementById("loading-fill").style.transform = `scaleX(${f})`;
  };
  try {
    step("Loading the game engine…", 0.15);
    const pyodide = await loadPyodide({ indexURL: PYODIDE_URL });
    step("Loading the rules…", 0.7);
    pyodide.FS.mkdirTree("/home/pyodide/skaterrpg/data");
    const base = new URL("../skaterrpg/", location.href);
    await Promise.all(PY_FILES.map(async f => {
      const res = await fetch(new URL(f, base));
      if (!res.ok) throw new Error(`Could not load ${f} (${res.status})`);
      pyodide.FS.writeFile(`/home/pyodide/skaterrpg/${f}`, await res.text());
    }));
    step("Lacing up…", 0.9);
    pyodide.runPython(`
import json, sys, traceback
sys.path.insert(0, "/home/pyodide")
from skaterrpg.webapi import WebGame
game = WebGame()
def call(name, args_json):
    try:
        return json.dumps({"ok": getattr(game, name)(*json.loads(args_json))})
    except Exception as e:
        return json.dumps({"error": f"{type(e).__name__}: {e}", "trace": traceback.format_exc()})
`);
    callPy = pyodide.globals.get("call");
    startScreen();
  } catch (err) {
    showError(err);
  }
}

function showError(err) {
  console.error(err);
  main.className = "app";
  main.innerHTML = `
    <h2>Something went wrong</h2>
    <p class="muted">Please send a screenshot of this to Claude.</p>
    <div class="error">${esc(String(err && err.stack || err))}</div>
    <button class="btn primary" id="reload">Reload</button>`;
  on("reload", () => location.reload());
}
window.addEventListener("error", e => showError(e.error || e.message));
window.addEventListener("unhandledrejection", e => showError(e.reason));

// ------------------------------------------------------------------ small helpers

function esc(s) {
  return String(s).replace(/[&<>"']/g, c => ({ "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;", "'": "&#39;" })[c]);
}
function on(id, fn, ev = "click") {
  const el = document.getElementById(id);
  if (el) el.addEventListener(ev, e => { try { fn(e); } catch (err) { showError(err); } });
}
function onAll(sel, fn) {
  main.querySelectorAll(sel).forEach(el => el.addEventListener("click", e => { try { fn(el, e); } catch (err) { showError(err); } }));
}
function render(html, fixed = false) {
  main.className = fixed ? "app fixed" : "app";
  main.innerHTML = html;
  window.scrollTo(0, 0);
}
const loadSave = () => { try { return localStorage.getItem(SAVE_KEY) || ""; } catch { return ""; } };
const writeSave = () => { try { const t = api("save"); if (t) localStorage.setItem(SAVE_KEY, t); } catch (err) { console.warn(err); } };
const pct = v => `${Math.round(v)}%`;
const signed = v => (v > 0 ? `+${v.toFixed(2)}` : v.toFixed(2));
const title = s => s.charAt(0).toUpperCase() + s.slice(1);

function skaterCard(s, withPrograms = true, categoryOverride = null) {
  const category = categoryOverride || s.category;
  const stats = s.stats.map(st => `
    <div class="stat"><span>${esc(title(st.name))}</span>
      <span class="meter"><span class="pot" style="width:${st.potential}%"></span><span class="cur" style="width:${st.current}%"></span></span>
      <span class="mono small">${st.current}/${st.potential}</span></div>`).join("");
  const tags = [
    ...s.strengths.map(f => `<span class="tag good">+ ${esc(f)}</span>`),
    ...s.weaknesses.map(f => `<span class="tag bad">− ${esc(f)}</span>`),
    ...s.traits.map(t => `<span class="tag">${esc(t)}</span>`),
  ].join("");
  const programs = withPrograms ? `
    <div class="stack small">
      ${category === "novice" ? "" : `<div><h3>Short program</h3><p class="mono">${esc(s.programs.short.join("  "))}</p></div>`}
      <div><h3>Free skating</h3><p class="mono">${esc(s.programs.free.join("  "))}</p></div>
    </div>` : "";
  return `
    <div class="card">
      <div class="row"><h2>${esc(s.name)}</h2><span class="mono muted">${s.age}</span></div>
      <p class="muted small">${esc(s.club)} · ${esc(s.blurb)}</p>
      <div class="stack">${stats}</div>
      <p class="small muted">Current / potential · reputation ${s.reputation}${s.reputation_bonus ? ` (+${s.reputation_bonus} on each component)` : ""} · composure ${s.composure} · energy ${s.energy} · condition ${esc(s.condition)} · Competitive Judgment ${s.competitive_judgment} <span class="muted">(simulation only)</span></p>
      ${tags ? `<div class="tags">${tags}</div>` : ""}
      ${programs}
    </div>`;
}

// ------------------------------------------------------------------ start and recruiting

function startScreen() {
  const saved = loadSave();
  const summary = saved ? api("summary", saved) : null;
  render(`
    <h1 class="brand">Figure Skater RPG</h1>
    <p class="muted">Coach a skater from childhood to the podium.</p>
    <div class="stack">
      ${summary ? `<button class="btn primary" id="continue">Continue career<small>${esc(summary.name)} · ${esc(summary.season)}, week ${summary.week}</small></button>` : ""}
      <button class="btn ${summary ? "" : "primary"}" id="new">New career<small>Choose one of three skaters and train her week by week</small></button>
      <button class="btn" id="quick">Quick competition<small>One event with a random skater, nothing saved</small></button>
    </div>
    <p class="muted small">Play on a phone in portrait with both thumbs, or on a computer with the keys W S X and O L .</p>`);
  on("continue", () => weekScreen(api("load", saved)));
  on("new", () => {
    if (summary) {
      render(`<h2>Start over?</h2><p>This replaces your saved career with ${esc(summary.name)}.</p>
        <button class="btn primary" id="yes">Yes, new career</button><button class="btn" id="no">Keep my career</button>`);
      on("yes", () => chooseRecruit("career"));
      on("no", startScreen);
    } else chooseRecruit("career");
  });
  on("quick", () => chooseRecruit("quick"));
}

// A name the player may change; empty keeps the one she has.
const nameField = (id, label, value) => `
  <label class="field" for="${id}"><span>${label}</span><input id="${id}" type="text" value="${esc(value)}" maxlength="24" autocomplete="off" autocapitalize="words" spellcheck="false" enterkeyhint="done"></label>`;
const typed = id => document.getElementById(id)?.value || "";

// Three skaters side by side, as in the club's off-season search. `rows`: the same three again.
function chooseRecruit(mode, rows = api("roll_recruits")) {
  render(`
    <div class="topbar"><button class="link" id="back">‹ Back</button><h3>Choose your skater</h3></div>
    ${rows.map((s, i) => `${skaterCard(s, false)}
      <button class="btn primary" data-pick="${i}">Choose ${esc(s.name)}</button>`).join("")}
    <button class="btn" id="again">Find three others</button>`);
  on("back", startScreen);
  on("again", () => { chooseRecruit(mode); window.scrollTo(0, 0); });
  onAll("[data-pick]", el => { showRecruit(mode, rows, Number(el.dataset.pick)); window.scrollTo(0, 0); });
}

function showRecruit(mode, rows, index) {
  const s = api("show_recruit", index);
  let selectedCategory = s.category_options.recommended;
  const choices = s.category_options.eligible;
  // The card previews the programs she would skate in the chosen category.
  const card = () => skaterCard({ ...s, programs: s.programs_by_category[selectedCategory] }, true, selectedCategory);
  render(`
    <div class="topbar"><button class="link" id="back">‹ All three</button><h3>Recruit</h3></div>
    <div id="recruit-card">${card()}</div>
    <div class="card">
      <h3>Choose competition category</h3>
      <p class="small muted">Eligibility is based on age on July 1. Your choice is locked for the season.</p>
      <div class="chips" id="category-choices">
        ${choices.map(c => `<button class="chip" data-category="${c.id}" aria-pressed="${c.id === selectedCategory}">${esc(c.label)}</button>`).join("")}
      </div>
      <p class="small muted">Default selection: ${esc(choices.find(c => c.id === selectedCategory).label)}. You can choose any eligible category.</p>
    </div>
    <div class="card">
      <h3>${mode === "career" ? "Names" : "Name"}</h3>
      ${nameField("skater-name", "Skater", s.name)}
      ${mode === "career" ? nameField("club-name", "Your club", s.club) : ""}
      ${mode === "career" ? `<p class="small muted">You can't change these later.</p>` : ""}
    </div>
    <button class="btn primary" id="take">Take her</button>`);
  on("back", () => chooseRecruit(mode, rows));
  onAll("#category-choices .chip", el => {
    selectedCategory = el.dataset.category;
    main.querySelectorAll("#category-choices .chip").forEach(b => b.setAttribute("aria-pressed", String(b === el)));
    document.getElementById("recruit-card").innerHTML = card();
  });
  on("take", () => {
    const r = api("take_recruit", mode, selectedCategory, typed("skater-name"), typed("club-name"));
    if (mode === "career") { writeSave(); weekScreen(r); } else eventScreen(r.events, r.category);
  });
}

function eventScreen(events, category) {
  render(`
    <div class="topbar"><button class="link" id="back">‹ Start</button><h3>Quick competition</h3></div>
    <h2>Which competition?</h2>
    <p class="small muted">${esc(title(category))} category · ${category === "novice" ? "Free Skate only" : "Short Program + Free Skate"}</p>
    <div class="list">${events.map(e => `<button class="item" data-id="${e.id}"><span class="code">${esc(e.level.split(" ")[0])}</span><span>${esc(e.name)}<br><span class="why">${esc(e.level)}</span></span><span></span></button>`).join("")}</div>`);
  on("back", startScreen);
  onAll(".item", el => Competition.start(api("start_competition", el.dataset.id), "quick"));
}

// ------------------------------------------------------------------ the week (career hub)

// Category is selected once per season, using age on July 1.
function categorySelectionScreen(w) {
  render(`
    <div class="topbar"><button class="link" id="menu">‹ Menu</button><h3>Age ${w.skater.age} · Season setup</h3></div>
    <h2>Choose her competition category</h2>
    <p class="muted">Select one age-eligible category; this choice stays locked until next season.</p>
    <div class="stack">
      ${w.category_options.map(c => `<button class="btn" data-category="${c.id}">${esc(c.label)}<small>${c.id === "novice" ? "Free Skate only" : "Short Program + Free Skate"}</small></button>`).join("")}
    </div>
    <button class="btn" id="retire">Retire ${esc(w.skater.name)}<small>Ends her career. The club then signs its next skater</small></button>`);
  on("menu", startScreen);
  on("retire", () => farewellScreen(undefined, backToWeek));
  onAll("[data-category]", el => {
    const next = api("set_category", el.dataset.category);
    writeSave();
    weekScreen(next);
  });
}

// Keep each program, or design a new one and buy its choreography.
function seasonProgramsScreen(v = api("season_programs"), news = []) {
  render(`
    <div class="topbar"><button class="link" id="menu">‹ Menu</button><h3>${esc(v.season)}</h3></div>
    <h2>Keep her programs, or make new ones?</h2>
    ${v.message ? note(v) : ""}${news.length ? `<div class="banner">${news.map(esc).join("<br>")}</div>` : ""}
    <p class="muted small">Keeping one is free and she already knows it, but her component marks (PCS) hardly rise with repeated programs: artistry, musicality and skating skills grow about half as fast with one, and very little with only repeated ones. For a new one you design the layout first, then choose the choreography: cheap, moderate or fancy. Club funds <b>${esc(v.funds)}</b>.</p>
    ${v.programs.map(p => `<div class="card"><h3>${esc(p.name)}</h3>
      <p class="mono small">${esc(p.elements.join("  "))}</p>
      <p class="small muted">Base value ${p.base.toFixed(2)} · choreography ${p.choreo} (${esc(p.tier)}) · familiarity ${p.familiarity}</p>
      ${p.repeated ? `<p class="small"><b>Repeated program:</b> skated for ${p.repeated} season${p.repeated === 1 ? "" : "s"} already.</p>` : ""}
      ${p.problems.length ? `<p class="small loss">${p.problems.map(esc).join("<br>")}</p>` : ""}
      <button class="btn" data-new="${p.segment}">Make a new ${p.segment} program</button></div>`).join("")}
    <button class="btn primary" id="keep">Continue with ${v.programs.length > 1 ? "these programs" : "this program"}<small>Then: the season plan</small></button>`);
  on("menu", startScreen);
  onAll("[data-new]", el => { api("draft_program", el.dataset.new); programScreen(el.dataset.new, "new"); });
  on("keep", () => { const w = api("confirm_programs"); writeSave(); weekScreen(w); });
}

// The layout is designed; what the club pays decides the choreography's quality.
function choreographyChoice(segment, message = "") {
  const v = api("preparation", segment);
  render(`
    <div class="topbar"><button class="link" id="back">‹ Layout</button><h3>${esc(v.name)}</h3></div>
    <h2>Who makes the choreography?</h2>
    ${message ? `<div class="banner warn">${esc(message)}</div>` : ""}
    <p class="muted small">Better choreography raises the Composition mark all season. A new program starts at familiarity 20, so plan some run-throughs. Club funds <b>${esc(v.funds)}</b>.</p>
    <div class="stack">${v.tiers.map(t => `<button class="btn" data-tier="${t.id}" ${t.affordable ? "" : "disabled"}>${esc(t.label)} · ${esc(t.cost)}<small>Quality ${t.low} to ${t.high}, sometimes better${t.affordable ? "" : " · the club can't pay this"}</small></button>`).join("")}</div>
    <button class="btn" id="drop">Keep the old program after all</button>`);
  on("back", () => programScreen(segment, "new"));
  on("drop", () => seasonProgramsScreen());
  onAll("[data-tier]", el => {
    const r = api("adopt_program", el.dataset.tier);
    if (!r.ok) return choreographyChoice(segment, r.message);
    writeSave();
    seasonProgramsScreen(r);
  });
}

function weekScreen(w) {
  if (w.retired) return farewellScreen();
  if (!w.category_locked) return categorySelectionScreen(w);
  if (!w.programs_ready) return seasonProgramsScreen(api("season_programs"), w.news);
  if (!w.plan_ready) return calendarScreen();
  const s = w.skater;
  const energyColor = s.energy > 60 ? "var(--good)" : s.energy > 30 ? "var(--warn)" : "var(--bad)";
  const news = [...w.reports, ...w.sessions.reports, ...w.news];
  const hurt = w.injury ? "disabled" : "";
  const actions = w.competition ? `
      <button class="btn primary" id="compete" ${w.can_enter && !w.injury ? "" : "disabled"}>Compete<small>${esc(w.competition)} · ${w.entry_fee ? `entry fee ${esc(w.entry_fee)}` : "free entry"}</small></button>
      ${w.can_enter ? "" : `<p class="small">The club has ${esc(w.funds)} and can't pay the entry fee.</p>`}
      ${w.injury ? `<p class="small">She can't compete with her injury.</p>` : ""}
      <button class="btn" id="withdraw">Withdraw<small>She rests instead</small></button>` : `
      <h3>Training session ${w.sessions.done + 1} of ${w.sessions.total} this week</h3>
      <button class="btn primary" id="train" ${hurt}>Train an element<small>Jumps, spins, steps</small></button>
      <div class="grid2">
        <button class="btn" id="attributes">Train an attribute<small>Jumping, spinning, footwork, skating, music, mind, fitness</small></button>
        <button class="btn" id="rest">Rest<small>Energy about +${w.rest_gain}</small></button>
      </div>
      <div class="grid2">
        ${w.category === "novice" ? "" : `<button class="btn" id="run-short" ${hurt}>Run-through SP<small>Familiarity about +${w.run_through_gain}</small></button>`}
        <button class="btn" id="run-free" ${hurt}>Run-through FS<small>Familiarity about +${w.run_through_gain}</small></button>
      </div>`;
  render(`
    <div class="topbar"><button class="link" id="menu">‹ Menu</button><h3>Week ${w.week} of ${w.weeks}</h3></div>
    ${news.length ? `<div class="banner">${news.map(esc).join("<br>")}</div>` : ""}
    <div class="card">
      <h2>${esc(s.name)}</h2>
      <p><b>${esc(w.season_label)}</b></p>
      <div class="stat"><span>Energy</span><span class="meter"><span class="cur" style="width:${s.energy}%;background:${energyColor}"></span></span><span class="mono small">${s.energy}</span></div>
      <p class="small">Condition: <b>${esc(s.condition)}</b> (${s.condition_mod >= 0 ? "+" : ""}${s.condition_mod}) · ${w.off_season ? "Off-season" : "Season"} · Club funds <b>${esc(w.funds)}</b></p>
      <p class="small muted">${w.competition ? `Competition week: ${esc(w.competition)}. No training this week.` : w.next ? `Next: ${esc(w.next.name)} in ${w.next.in} week${w.next.in === 1 ? "" : "s"} (week ${w.next.week})` : "No competitions entered. See Season plan."}</p>
    </div>
    ${w.injury ? `<div class="banner warn"><b>Injured: ${esc(w.injury.name)}</b> (${esc(w.injury.severity)}), ${esc(w.injury.text)}. Until then she can only rest or do mental training and musicality.</div>` : ""}
    ${w.injury_risk ? `<div class="banner warn">${esc(w.injury_risk)}</div>` : ""}
    ${w.low_energy ? `<div class="banner warn">She is low on energy, so her condition is poor and she'll skate worse. Consider resting.</div>` : ""}
    ${w.rule_problems.length ? `<div class="banner warn">Her programs don't match this season's rules yet. See Programs.</div>` : ""}
    ${w.invitations.length ? `<div class="banner">Invitation waiting: ${w.invitations.map(esc).join(", ")}. Answer in the season plan.</div>` : ""}
    <div class="stack">${actions}</div>
    <div class="grid2">
      <button class="btn" id="programs">Programs</button>
      <button class="btn" id="caps">Capabilities</button>
      <button class="btn" id="calendar">Season plan</button>
      <button class="btn" id="skater">Her profile</button>
    </div>
    <div class="grid2">
      <button class="btn" id="record">Career record</button>
      <button class="btn" id="rivals">Rivals</button>
    </div>
    <button class="btn" id="club">Club<small>Funds ${esc(w.funds)} · upgrades${w.off_season ? " · new skaters" : ""}</small></button>`);
  on("club", () => clubScreen());
  on("record", () => recordScreen());
  on("rivals", rivalsScreen);
  const done = r => { writeSave(); weekScreen(r); };
  on("menu", startScreen);
  on("train", () => trainScreen("jump"));
  on("attributes", attributeScreen);
  on("rest", () => done(api("rest")));
  if (w.category !== "novice") on("run-short", () => done(api("run_through", "short")));
  on("run-free", () => done(api("run_through", "free")));
  on("withdraw", () => done(api("withdraw")));
  on("compete", () => checkPrograms());
  on("programs", () => programScreen("short", "week"));
  on("caps", capabilityScreen);
  on("calendar", () => calendarScreen());
  on("skater", () => {
    render(`<div class="topbar"><button class="link" id="back">‹ Week</button><h3>Profile</h3></div>${skaterCard(api("skater_view", null))}`);
    on("back", backToWeek);
  });
}
const backToWeek = () => weekScreen(api("week", null, ""));

function checkPrograms() {
  const issues = api("program_check");
  if (!issues.length) return Competition.start(api("start_competition", null), "career");
  render(`
    <h2>Before you go</h2>
    <div class="banner warn">${issues.map(esc).join("<br>")}</div>
    <button class="btn primary" id="go">Skate anyway</button>
    <button class="btn" id="edit">Edit programs</button>
    <button class="btn" id="back">Back to the week</button>`);
  on("go", () => Competition.start(api("start_competition", null), "career"));
  on("edit", () => programScreen("short", "week"));
  on("back", backToWeek);
}

// ------------------------------------------------------------------ training, capabilities, calendar

const KIND_TABS = [["jump", "Jumps"], ["combo", "Combinations"], ["spin", "Spins"], ["step", "Steps"], ["choreo", "Choreo"]];

// A jump's hand pattern as dots: blue left thumb, red right thumb, both = a pair.
const HANDS = { L: "left", R: "right", B: "both" };
const handDots = hands => hands ? `<span class="hands" role="img" aria-label="Pattern: ${[...hands].map(h => HANDS[h]).join(", ")}">${[...hands].map(h => `<i class="${h}"></i>`).join("")}</span>` : "";

function elementRows(rows, clickable) {
  return rows.map(r => `
    <button class="item" data-code="${r.code}" ${clickable(r) ? "" : "disabled"}>
      <span class="code">${esc(r.label || r.code)}</span>
      <span>${esc(r.name)}${handDots(r.hands) || "<br>"}<span class="why status-${r.status}">${esc(r.status_text || r.status)}${r.limit < 100 && r.limit > 0 ? ` · limit ${r.limit}%` : ""}${r.reason ? ` · ${esc(r.reason)}` : ""}</span></span>
      <span class="pct">${pct(r.training)}</span>
    </button>`).join("");
}

function trainScreen(kind) {
  const rows = api("elements", kind);
  render(`
    <div class="topbar"><button class="link" id="back">‹ Week</button><h3>Train one element</h3></div>
    <div class="chips">${KIND_TABS.map(([k, n]) => `<button class="chip" data-kind="${k}" aria-pressed="${k === kind}">${n}</button>`).join("")}</div>
    <p class="muted small">${kind === "combo" ? "A jump behind another one is a skill of its own. It opens once the jump alone is at 80%, and is always harder than the jump alone."
      : kind === "spin" ? "One mastery per spin: every 20% is a level, Level 4 from 80%. A flying spin opens when its basic position is at Level 2. A combination spin can't pass her weakest basic spin (camel, sit, layback). Her programs always use the level she has."
      : "One element for this session. It also builds the attribute behind it a little. Greyed out: locked (learn the one below first) or nothing left to gain."}</p>
    ${kind === "jump" || kind === "combo" ? `<p class="muted small">The dots are the jump's button pattern: <span class="hands key"><i class="L"></i></span> left thumb, <span class="hands key"><i class="R"></i></span> right, <span class="hands key"><i class="B"></i></span> both at once.</p>` : ""}
    <div class="list">${elementRows(rows, r => r.trainable)}</div>`);
  on("back", backToWeek);
  onAll(".chip", el => trainScreen(el.dataset.kind));
  onAll(".item", el => { const r = api("train", el.dataset.code); writeSave(); weekScreen(r); });
}

function attributeScreen() {
  render(`
    <div class="topbar"><button class="link" id="back">‹ Week</button><h3>Train an attribute</h3></div>
    <p class="muted small">One session. At her limit, training raises the limit itself, more slowly. Jump quality gives clean jumps a better chance of high GOE. Jumping, Spinning and Footwork also grow a little when you train single elements; training them here can, rarely, raise their limit.</p>
    <div class="list">${api("attributes").map(a => `
      <button class="item attr" data-id="${a.id}" ${a.trainable ? "" : "disabled"}>
        <span><b>${esc(a.label)}</b><br><span class="why">${esc(a.about)}${a.also.length ? `. Also a little ${esc(a.also.join(", "))}` : ""}</span>${a.at_limit ? `<br><span class="why status-learning">${a.trainable || a.injured ? a.rare_limit ? "At her limit. Training rarely raises it" : `At her limit. Training can still raise it by ${a.limit_left}` : "As far as she can go"}</span>` : ""}${a.injured ? `<br><span class="why">Not while she is injured</span>` : ""}${a.held_back ? `<br><span class="why">Grows less while she repeats a program</span>` : ""}
          <span class="meter"><span class="pot" style="width:${a.potential}%"></span><span class="cur" style="width:${a.current}%"></span></span></span>
        <span class="mono small">${a.current}/${a.potential}</span>
      </button>`).join("")}</div>`);
  on("back", backToWeek);
  onAll(".item", el => { const r = api("train_attribute", el.dataset.id); writeSave(); weekScreen(r); });
}

function capabilityScreen() {
  const c = api("capabilities");
  const cell = x => x ? `<td><span class="status-${x.status}">${x.training}</span>${x.limit < 100 && x.limit > 0 ? `<span class="muted">(${x.limit})</span>` : ""}</td>` : "<td></td>";
  const table = (rows, heads) => `<div class="scroll"><table>
      <tr><th class="l"></th>${heads.map(h => `<th>${h}</th>`).join("")}</tr>
      ${rows.map(r => `<tr><td class="l">${esc(r.family)}</td>${r.cells.map(cell).join("")}</tr>`).join("")}
    </table></div>`;
  render(`
    <div class="topbar"><button class="link" id="back">‹ Week</button><h3>Capabilities</h3></div>
    <p class="small muted">Training % per element. <span class="status-mastered">Green</span> mastered (85+), <span class="status-learned">blue</span> learned (50+), <span class="status-learning">amber</span> learning. (n) = her natural limit. Only a few exceptional jumpers can ever learn the 3A or quads.</p>
    <div class="card"><h3>Jumps</h3>${table(c.jumps, ["1", "2", "3", "4"])}</div>
    <div class="card"><h3>Jumps in combination</h3><p class="small muted">As the second or third jump. Opens at 80% of the jump alone.</p>${table(c.combos, ["1", "2", "3", "4"])}</div>
    <div class="card"><h3>Spins</h3><p class="small muted">One mastery each, a level every 20%.</p><div class="scroll"><table>${c.spins.map(r => `<tr><td class="l">${esc(r.label)}</td><td><span class="status-${r.status}">${r.training}%</span></td><td>${esc(r.status_text)}</td></tr>`).join("")}</table></div></div>
    <div class="card"><h3>Steps and choreography</h3>${table(c.others, ["B", "1", "2", "3", "4"])}</div>`);
  on("back", backToWeek);
}

function calendarScreen(v = api("plan_view")) {
  const result = r => r.place ? `${r.place}/${r.of}` : "";
  const button = r => r.state === "invited" && !r.now && !r.past
    ? `<button class="link" data-answer="yes" data-id="${r.id}">Accept</button><button class="link" data-answer="no" data-id="${r.id}">Decline</button>`
    : r.can_change ? `<button class="link" data-plan="${r.chosen ? "remove" : "add"}" data-id="${r.id}">${r.chosen ? "Remove" : "Add"}</button>` : result(r);
  render(`
    <div class="topbar">${v.ready ? `<button class="link" id="back">‹ Week</button>` : `<button class="link" id="menu">‹ Menu</button>`}<h3>${esc(v.season)}</h3></div>
    <h2>Season plan</h2>
    <p class="muted small">${v.ready ? "" : "Choose her competitions. You can change this later, until the week before each event. "}A week with a competition has no training. Goals have to be earned.</p>
    <div class="card"><p class="small">Club funds <b>${esc(v.funds)}</b> · entry fees of this plan <b>${esc(v.planned_fees)}</b></p>
      ${v.fees_too_high ? `<p class="small loss">She needs prize money along the way to pay for all of this.</p>` : ""}</div>
    ${v.olympics ? `<div class="banner">${esc(v.olympics)}</div>` : ""}
    ${v.message ? `<div class="banner warn">${esc(v.message)}</div>` : ""}
    ${v.events.some(r => r.state === "invited" && !r.now && !r.past) ? `<div class="banner">She is invited to the Grand Prix. Accept or decline below; an invitation stays open until the week before the event.</div>` : ""}
    <div class="list">${v.events.map(r => `
      <div class="item plan${r.past && !r.place ? " off" : ""}" style="cursor:default"><span class="code">Wk ${r.week}</span>
        <span><b>${esc(r.name)}</b>${r.state_text ? ` <span class="tag${r.entered ? " good" : ""}">${esc(r.state_text)}</span>` : ""}<br><span class="why">${esc(r.level)}${r.past || r.place ? "" : ` · ${esc(r.how)}<br>${esc(r.money)}<br><span class="${r.mentality_short ? "loss" : ""}">Asks for mentality ${r.mentality}</span>`}</span></span>
        <span class="row">${button(r)}</span></div>`).join("")}</div>
    ${v.ready ? "" : `<button class="btn primary" id="confirm">Start the season<small>${v.competitions} competition${v.competitions === 1 ? "" : "s"} entered</small></button>`}`);
  const show = r => { writeSave(); const y = window.scrollY; calendarScreen(r); window.scrollTo(0, y); };
  on("back", backToWeek);
  on("menu", startScreen);
  on("confirm", () => { const w = api("plan_confirm"); writeSave(); weekScreen(w); });
  onAll("[data-plan]", el => show(api("plan_set", el.dataset.id, el.dataset.plan === "add")));
  onAll("[data-answer]", el => show(api("plan_answer", el.dataset.id, el.dataset.answer === "yes")));
}

// ------------------------------------------------------------------ rivals

function rivalsScreen() {
  const rows = api("rivals");
  render(`
    <div class="topbar"><button class="link" id="back">‹ Week</button><h3>Rivals</h3></div>
    <p class="small muted">Skaters she has met at least twice. You only see results from events you skated in.</p>
    ${rows.length ? `<div class="list">${rows.slice(0, 40).map(r => `
      <div class="item${r.retired ? " off" : ""}" style="cursor:default"><span class="code">${r.ahead}–${r.behind}</span>
        <span><b>${esc(r.name)}</b><br><span class="why">${r.retired ? "Retired" : `${r.age} · ${esc(title(r.category))}`} · met ${r.met}×<br>Best: ${r.best.place}. at ${esc(r.best.event)}<br>Last: ${r.last.place}. at ${esc(r.last.event)}</span></span><span></span></div>`).join("")}</div>
      <p class="small muted">The first number is how often she finished ahead of them.</p>` : `<div class="card"><p>Nobody yet. Rivals show up here once she meets them a second time.</p></div>`}`);
  on("back", backToWeek);
}

// ------------------------------------------------------------------ club

const note = v => v.message ? `<div class="banner ${v.ok ? "" : "warn"}">${esc(v.message)}</div>` : "";
function redraw(show, ...args) { const y = window.scrollY; show(...args); window.scrollTo(0, y); }

function clubScreen(c = api("club")) {
  render(`
    <div class="topbar"><button class="link" id="back">‹ Week</button><h3>Club</h3></div>
    ${note(c)}
    <div class="card"><h2>${esc(c.name)}</h2>
      <p>Funds <b class="mono">${esc(c.funds)}</b></p>
      <div class="stat"><span>Reputation</span><span class="meter"><span class="cur" style="width:${c.reputation}%"></span></span><span class="mono small">${c.reputation}</span></div>
      <p class="small muted">Club reputation grows with a whole season's results and brings better recruits. Entry fees of the season plan still to pay: ${esc(c.planned_fees)}.</p></div>
    <button class="btn" id="scout" ${c.scouting_closed ? "disabled" : ""}>Look for a new skater<small>${esc(c.scouting_closed || "Three candidates each season. Signing one ends your skater's career")}</small></button>
    <button class="btn" id="retire">Retire ${esc(c.skater)}<small>Ends her career. The club then signs its next skater</small></button>
    <h3>Training upgrades</h3>
    <p class="small muted">Permanent, and they stay for every skater of the club.</p>
    <div class="list">${c.upgrades.map(u => `<div class="item money"><span><b>${esc(u.label)}</b> <span class="tag">${esc(u.level_name)}${u.bonus ? ` +${u.bonus}%` : ""}</span><br><span class="why">${esc(u.about)}${u.cost ? `<br>Next: ${esc(u.next_name)}, +${u.next_bonus}% training gain` : ""}</span></span>
      ${u.cost ? `<button class="link buy" data-area="${u.id}" ${u.affordable ? "" : "disabled"}>${esc(u.cost)}</button>` : `<span class="small muted">Top level</span>`}</div>`).join("")}</div>
    ${c.alumni.length ? `<h3>Former skaters</h3><div class="list">${c.alumni.map((a, i) => `<button class="item money" data-alumna="${i}"><span><b>${esc(a.name)}</b><br><span class="why">Retired at ${a.age} · gold ${a.record.medals[0]}, silver ${a.record.medals[1]}, bronze ${a.record.medals[2]}</span></span><span class="muted">›</span></button>`).join("")}</div>` : ""}
    <h3>Income and expenses</h3>
    ${c.seasons.length ? c.seasons.map((s, n) => `<details class="card" ${n ? "" : "open"}><summary>${esc(s.label)}: <span class="${s.gain ? "gain" : "loss"}">${esc(s.balance)}</span></summary>
      <p class="small">Income <b>${esc(s.income)}</b> · expenses <b>${esc(s.expenses)}</b></p>
      ${s.rows.map(r => `<div class="ledger small"><span>${esc(r.text)}<br><span class="muted">Week ${r.week}</span></span><span class="mono ${r.gain ? "gain" : ""}">${esc(r.amount)}</span></div>`).join("")}</details>`).join("")
    : `<div class="card"><p>No income or expenses yet.</p></div>`}`);
  on("back", backToWeek);
  on("scout", () => scoutScreen());
  on("retire", () => farewellScreen());
  onAll("[data-area]", el => { const v = api("buy_upgrade", el.dataset.area); writeSave(); clubScreen(v); });
  onAll("[data-alumna]", el => { const a = c.alumni[Number(el.dataset.alumna)]; recordScreen(a.record, a.name, clubScreen); });
}

// Her career on one screen: first to decide, then to say goodbye.
function farewellScreen(r = api("farewell"), back = () => clubScreen()) {
  render(`
    ${r.retired ? "" : `<div class="topbar"><button class="link" id="back">‹ Back</button><h3>Retire</h3></div>`}
    <h2>${r.retired ? `Thank you, ${esc(r.name)}` : `Retire ${esc(r.name)}?`}</h2>
    ${r.injury ? `<div class="banner warn"><b>Career-ending injury: ${esc(r.injury)}.</b> She can never compete again.</div>` : ""}
    <p>${r.retired ? `She retires at ${r.age} ${!r.years ? "before her first competition" : "after "}${!r.years ? "" : r.years === 1 ? "one season of competition" : `${r.years} seasons of competition`} for ${esc(r.club)}. Her record stays with the club.`
      : `Her career ends for good and she can't come back. Her record stays with the club, and you choose the next skater from three candidates.`}${r.off_season ? "" : " The next skater starts with the new season; the rest of this one passes."}</p>
    ${r.retired ? `<button class="btn primary" id="next">Choose the next skater</button>`
      : `<button class="btn primary" id="yes">Yes, retire her</button><button class="btn" id="no">No, keep skating</button>`}
    ${recordBody(r)}`);
  on("back", back);
  on("no", back);
  on("yes", () => { const done = api("retire"); writeSave(); farewellScreen(done); window.scrollTo(0, 0); });
  on("next", () => scoutScreen(true));
}

function scoutScreen(retired = false, news = null) {
  const rows = api("candidates"), search = api("candidate_search");
  writeSave();  // the same three stay on offer all season
  render(`
    <div class="topbar"><button class="link" id="back">‹ ${retired ? "Farewell" : "Club"}</button><h3>New skater</h3></div>
    <p class="small muted">${retired ? "Choose who joins the club now." : "The club has one skater at a time. If you sign one of them, your current skater retires."} Money, upgrades and club reputation stay.${search ? ` Club funds <b>${esc(search.funds)}</b>.` : ""}</p>
    ${news ? note(news) : ""}
    ${rows.map((s, i) => `${skaterCard(s, false)}
      <button class="btn primary" data-sign="${i}" ${s.affordable ? "" : "disabled"}>Sign ${esc(s.name)}<small>Signing fee ${esc(s.fee)}${s.affordable ? "" : " · the club can't pay this"}</small></button>`).join("")}
    ${search ? `<button class="btn" id="refresh" ${search.affordable ? "" : "disabled"}>See three others<small>${esc(search.cost)}${search.affordable ? "" : " · the club can't pay this"}</small></button>` : ""}`);
  on("refresh", () => { const r = api("refresh_candidates"); scoutScreen(true, r); window.scrollTo(0, 0); });
  on("back", () => retired ? farewellScreen() : clubScreen());
  onAll("[data-sign]", el => {
    const s = rows[Number(el.dataset.sign)], now = api("skater_view", null);
    const sign = () => { const w = api("sign", Number(el.dataset.sign), typed("skater-name")); writeSave(); weekScreen(w); };
    render(`<h2>Sign ${esc(s.name)}?</h2>
      <p>${retired ? "" : `${esc(now.name)} will retire for good. Her record stays in the club. `}The signing fee is ${esc(s.fee)}.</p>
      <div class="card">${nameField("skater-name", "Her name", s.name)}</div>
      <button class="btn primary" id="yes">Yes, sign her</button><button class="btn" id="no">${retired ? "Back to all three" : `No, keep ${esc(now.name)}`}</button>`);
    on("yes", sign);
    on("no", () => scoutScreen(retired));
  });
}

// ------------------------------------------------------------------ choreography and costumes

function prepareScreen(segment, back, v = api("preparation", segment), pick = null) {
  const done = r => { writeSave(); prepareScreen(segment, back, r); };
  const worn = v.wardrobe.find(w => w.index === v.costume);
  const swatch = c => `<span class="swatch" style="background:${c}"></span>`;
  render(`
    <div class="topbar"><button class="link" id="back">‹ Program</button><h3>${esc(v.name)}</h3></div>
    ${note(v)}
    <p class="small">Club funds <b>${esc(v.funds)}</b></p>
    <div class="card"><h3>Choreography · ${esc(v.tier)}</h3>
      <div class="stat"><span>Quality</span><span class="meter"><span class="pot" style="width:${v.limit}%"></span><span class="cur" style="width:${v.quality}%"></span></span><span class="mono small">${v.quality}/${v.limit}</span></div>
      <div class="stat"><span>Familiarity</span><span class="meter"><span class="cur" style="width:${v.familiarity}%"></span></span><span class="mono small">${v.familiarity}</span></div>
      <p class="small muted">Quality raises Composition. Familiarity raises Presentation and makes elements safer. Run-throughs and competitions improve both.</p>
      <button class="btn" id="refresh" ${v.refresh.possible && v.refresh.affordable ? "" : "disabled"}>Refresh it<small>${esc(v.refresh.why || `${v.refresh.cost} · ${v.repeated ? "helps very little: this program is repeated" : "better quality, stays familiar, once a season"}`)}</small></button></div>
    <h3>New choreography</h3>
    <p class="small muted">Replaces this program's choreography; the elements stay. Familiarity starts over.${v.preseason ? " It costs more once the season has started." : " It costs more now, during the season."}</p>
    <div class="list">${v.tiers.map(t => `<div class="item money"><span><b>${esc(t.label)}</b><br><span class="why">Quality ${t.low} to ${t.high}, sometimes better</span></span>
      <button class="link buy" data-tier="${t.id}" ${t.affordable ? "" : "disabled"}>${esc(t.cost)}</button></div>`).join("")}</div>
    <h3>Costume</h3>
    <div class="list">
      ${v.wardrobe.map(w => `<button class="item money" data-wear="${w.index}"><span class="costume">${swatch(w.swatch)}${esc(w.text)}</span><span class="small ${w === worn ? "gain" : "muted"}">${w === worn ? "Wearing" : "Wear"}</span></button>`).join("")}
      <button class="item money" data-wear=""><span class="costume">${swatch("transparent")}Practice dress</span><span class="small ${worn ? "muted" : "gain"}">${worn ? "Wear" : "Wearing"}</span></button></div>
    <h3>Buy a costume</h3>
    <p class="small muted">Mostly for the look: a designer costume adds 0.1 to Presentation at most. Both programs can use it.</p>
    <div class="chips wrap">${v.costume_tiers.map(t => `<button class="chip" data-costume="${t.id}" aria-pressed="${pick === t.id}" ${t.affordable ? "" : "disabled"}>${esc(t.label)} ${esc(t.cost)}</button>`).join("")}</div>
    ${pick ? `<p class="small">Pick a colour to buy it:</p><div class="colours">${v.colours.map(c => `<button data-colour="${esc(c.name)}">${swatch(c.swatch)}<span>${esc(c.name)}</span></button>`).join("")}</div>` : ""}`);
  on("back", () => programScreen(segment, back));
  on("refresh", () => done(api("refresh_program", segment)));
  onAll("[data-tier]", el => {
    const t = v.tiers.find(x => x.id === el.dataset.tier);
    render(`<h2>${esc(t.label)} choreography?</h2><p>The club pays ${esc(t.cost)}. This replaces the choreography of her ${esc(v.name.toLowerCase())}, now at quality ${v.quality}, and familiarity starts over from ${v.familiarity}.</p>
      <button class="btn primary" id="yes">Yes, pay ${esc(t.cost)}</button><button class="btn" id="no">Keep the old one</button>`);
    on("yes", () => done(api("commission", segment, t.id)));
    on("no", () => prepareScreen(segment, back));
  });
  onAll("[data-wear]", el => { const r = api("wear", segment, el.dataset.wear === "" ? null : Number(el.dataset.wear)); writeSave(); redraw(prepareScreen, segment, back, r); });
  onAll("[data-costume]", el => redraw(prepareScreen, segment, back, { ...v, message: "" }, el.dataset.costume));
  onAll("[data-colour]", el => done(api("buy_costume", segment, pick, el.dataset.colour)));
}

// ------------------------------------------------------------------ career record

// Medals, best scores, achievements and every season's results.
function recordBody(r) {
  const change = d => d === null ? "" : ` <span class="${d < 0 ? "loss" : "gain"}">${d < 0 ? "−" : "+"}${Math.abs(d).toFixed(1)}</span>`;
  const [gold, silver, bronze] = r.medals;
  const medal = n => n <= 3 ? `<span class="medal m${n}">${n}</span>` : `<span class="medal">${n}</span>`;
  return `
    ${r.competitions ? `
    <div class="card">
      <div class="medals"><span>${medal(1)} ×${gold}</span><span>${medal(2)} ×${silver}</span><span>${medal(3)} ×${bronze}</span></div>
      <p class="small muted">${r.competitions} competition${r.competitions === 1 ? "" : "s"} · reputation ${r.reputation}${r.reputation_limit && r.reputation_limit < 100 ? ` (${esc(r.level)}s can reach ${r.reputation_limit})` : " of 100"}</p>
      ${r.best.map(b => `<p class="small">Personal best, ${esc(b.category)}: <b class="mono">${b.total.toFixed(2)}</b><br><span class="muted">${esc(b.event)}<br>${esc(b.season)}</span></p>`).join("")}
      <p class="small muted">Only international events count for personal and season bests.</p>
    </div>
    <h3>Major competitions</h3>
    <div class="card majors">${r.majors.map(m => `<div class="${m.starts ? "" : "muted"}"><span>${esc(m.label)}</span>
      <span class="won">${m.medals.map((n, i) => n ? `<span>${medal(i + 1)}${n > 1 ? ` ×${n}` : ""}</span>` : "").join("")}${m.starts && !m.medals.some(Boolean) ? `best ${ordinal(m.best)}` : ""}</span>
      <span class="small muted">${m.starts ? `${m.starts} start${m.starts === 1 ? "" : "s"}` : "–"}</span></div>`).join("")}</div>
    <h3>Achievements</h3>
    <div class="card">${r.achievements.map(a => `<p class="small"><b>${esc(a.label)}</b><br><span class="muted">${esc(a.event)}<br>${esc(a.season)}</span></p>`).join("")}</div>
    <h3>Seasons</h3>
    ${r.seasons.some(s => s.marks.length) ? `<p class="small muted">TES and PCS of the short program (SP) and free skate (FS) are averages over the season, with the change since the season before at the same level.</p>` : ""}
    ${r.seasons.map((s, i) => `<details class="card season"${i ? "" : " open"}><summary><span>${esc(s.label)}
      <span class="why">${s.results.length} competition${s.results.length === 1 ? "" : "s"}${s.season_best === null ? "" : ` · season best ${s.season_best.toFixed(2)}`}</span>
      ${s.marks.map(m => `<span class="why mono">${m.label} TES ${m.tes.toFixed(2)}${change(m.tes_change)} · PCS ${m.pcs.toFixed(2)}${change(m.pcs_change)}</span>`).join("")}</span></summary>
      <div class="list">${s.results.map(x => `<div class="item result">${medal(x.place)}
        <span>${esc(x.event)}<br><span class="why">${x.place} of ${x.of} · week ${x.week}${x.personal_best ? " · personal best" : ""}${x.marks.map(m => `<br>${m.label} TES ${m.tes.toFixed(2)} · PCS ${m.pcs.toFixed(2)}`).join("")}</span></span>
        <span class="mono">${x.total.toFixed(2)}</span></div>`).join("")}</div></details>`).join("")}`
    : `<div class="card"><p>No competitions yet. Her results, medals and achievements will be kept here, season by season.</p></div>`}`;
}

function recordScreen(r = api("record"), name = "Career record", back = null) {
  render(`
    <div class="topbar"><button class="link" id="back">‹ ${back ? "Club" : "Week"}</button><h3>${esc(name)}</h3></div>
    ${recordBody(r)}`);
  on("back", () => back ? back() : backToWeek());
}

// ------------------------------------------------------------------ program editor

function programScreen(segment, back) {
  const event = back === "competition";  // between the short and the free: only the free, for this event
  const fresh = back === "new";  // a new program being designed at the start of the season
  let p = event ? api("free_plan") : api("program", segment);
  if (!p.available_segments.includes(segment)) { segment = p.available_segments[0]; p = api("program", segment); }
  render(`
    <div class="topbar"><button class="link" id="back">‹ ${event ? "Results" : fresh ? "Back" : "Week"}</button><h3>${event ? "Free skate tonight" : fresh ? "New program" : "Programs"}</h3></div>
    ${event ? `<div class="banner"><b>${esc(p.situation)}</b><br>Changes count for this competition only.</div>` : fresh ? `<p>Design the layout, then choose the choreography.</p>
      <div class="chips wrap"><button class="chip" data-layout="current">Start from the old layout</button><button class="chip" data-layout="suggested">Suggest a layout</button></div>` : `<div class="chips">
      ${p.available_segments.map(seg => `<button class="chip" data-seg="${seg}" aria-pressed="${segment === seg}">${seg === "short" ? "Short program" : "Free skating"}</button>`).join("")}
    </div>`}
    <p class="small muted">${esc(title(p.category))} category · ${esc(p.name)}</p>
    ${p.rule_spec ? '<details class="card"><summary>Program rules</summary><p>' +
      (p.rule_spec.duration_seconds !== undefined ? 'Duration: ' + Math.floor(p.rule_spec.duration_seconds / 60) + ':' + String(p.rule_spec.duration_seconds % 60).padStart(2, '0') + ' ± ' + (p.rule_spec.duration_tolerance_seconds || 0) + 's<br>' : '') +
      (p.rule_spec.max_jump_elements !== undefined ? 'Jump elements: max ' + p.rule_spec.max_jump_elements + '<br>' : '') +
      (p.rule_spec.requires_axel ? 'Axel-type jump required<br>' : '') +
      (p.rule_spec.max_jump_rotations !== undefined ? 'Maximum rotations: ' + p.rule_spec.max_jump_rotations + '<br>' : '') +
      (p.rule_spec.max_combinations !== undefined ? 'Combinations/sequences: max ' + p.rule_spec.max_combinations + '<br>' : '') +
      (p.rule_spec.max_jumps_per_combination !== undefined ? 'Jumps per combination: max ' + p.rule_spec.max_jumps_per_combination + '<br>' : '') +
      (p.rule_spec.max_step_sequences !== undefined ? 'Step sequences: max ' + p.rule_spec.max_step_sequences + '<br>' : '') +
      (p.rule_spec.max_three_jump_combinations !== undefined ? 'With three jumps: max ' + p.rule_spec.max_three_jump_combinations + '<br>' : '') +
      (p.rule_spec.second_half_bonus ? 'Second-half bonus: base value ×' + p.rule_spec.second_half_bonus.factor + ' for the last ' + (p.rule_spec.second_half_bonus.jump_elements === 1 ? 'jump element' : p.rule_spec.second_half_bonus.jump_elements + ' jump elements') + '<br>' : '') +
      (p.rule_spec.max_choreographic_sequences !== undefined ? 'Choreographic sequences: max ' + p.rule_spec.max_choreographic_sequences + '<br>' : '') +
      (p.rule_spec.solo_jump ? 'Prescribed solo jump: ' + p.rule_spec.solo_jump + '<br>' : '') +
      (p.rule_spec.flying_spin ? 'Prescribed flying spin: ' + p.rule_spec.flying_spin + '<br>' : '') +
      (p.rule_spec.one_position_spin_alternatives && p.rule_spec.one_position_spin_alternatives.length ? 'One-position spin: ' + p.rule_spec.one_position_spin_alternatives.join(' or ') + '<br>' : '') +
      (p.rule_spec.spin_count !== undefined ? 'Spins required: ' + p.rule_spec.spin_count + '<br>' : '') +
      (p.rule_spec.max_spins !== undefined ? 'Maximum spins: ' + p.rule_spec.max_spins + '<br>' : '') +
      (p.rule_spec.spin_types && p.rule_spec.spin_types.length ? 'Spin types: ' + p.rule_spec.spin_types.join(', ') + '<br>' : '') +
      '</p><p class="small muted">' + esc(p.rule_spec.validation_status || '') + '</p>' +
      (p.rule_spec.unverified && p.rule_spec.unverified.length ? '<p class="small muted">Still to verify: ' + esc(p.rule_spec.unverified.join(', ').replaceAll('_', ' ')) + '</p>' : '') + '</details>' : ""}
    ${fresh ? "" : `<p class="small muted">Familiarity ${p.familiarity} · choreography ${p.choreo}. Each change costs familiarity${event ? ", so she is a little less safe tonight" : "; a run-through brings it back"}.</p>`}
    <p class="small">Planned base value <b class="mono">${p.base.toFixed(2)}</b></p>
    ${back === "week" ? `<button class="btn" id="prepare">Choreography and costume<small>Quality ${p.choreo} · familiarity ${p.familiarity}</small></button>` : ""}
    <p class="small"><b>To reorder:</b> drag an element by its handle, or press and hold anywhere on it. Each place only takes the kind of element it is for.</p>
    ${p.problems.length ? `<div class="banner warn">${p.problems.map(esc).join("<br>")}</div>` : ""}
    ${p.warnings.length ? `<div class="banner">${p.warnings.map(esc).join("<br>")}</div>` : ""}
    <div class="list" id="program">${p.elements.map((e, i) => `
      <div class="item prog${e.code ? "" : " empty"}" data-i="${i}">
        <button class="handle" aria-label="Move ${esc(e.code || e.place)}: drag, or use the arrow keys"><span class="num">${i + 1}</span><span class="grip">≡</span></button>
        <span><span class="place">${esc(e.place || "No place for this")}</span><br>${e.code ? `<span class="mono"><b>${esc(e.code)}</b></span><br><span class="why">${e.training.map(pct).join(" / ")} · ${e.status.join(" / ")}</span>${e.bonus ? `<br><span class="why status-mastered">Second-half bonus</span>` : ""}${e.notes.map(n => `<br><span class="why ${e.full ? "" : "loss"}">${esc(n)}</span>`).join("")}` : `<span class="why">Empty${e.fits ? ` · ${esc(e.fits)}` : ""}</span>`}</span>
        <span class="row">
          ${e.place ? `<button class="link" data-act="set" data-i="${i}">${e.code ? "Change" : "Choose"}</button>` : ""}
          ${e.code ? `<button class="link" data-act="clear" data-i="${i}" aria-label="Empty this place">✕</button>` : ""}
        </span>
      </div>`).join("")}</div>
    ${event ? `<button class="btn primary" id="skate">Skate this free program</button>` : ""}
    ${fresh ? `<button class="btn primary" id="choreograph">Layout is ready<small>Next: cheap, moderate or fancy choreography</small></button>` : ""}`);
  on("back", event ? () => Competition.sheet(Competition.short) : fresh ? () => seasonProgramsScreen() : backToWeek);
  on("choreograph", () => choreographyChoice(segment));
  onAll("[data-layout]", el => { api("draft_program", segment, el.dataset.layout); programScreen(segment, back); });
  on("skate", () => Competition.dispatch(api("next_segment")));
  on("prepare", () => prepareScreen(segment, back));
  onAll("[data-seg]", el => programScreen(el.dataset.seg, back));
  onAll("[data-act]", el => {
    const i = Number(el.dataset.i), act = el.dataset.act;
    if (act === "set") return pickElement(segment, i, back);
    const y = window.scrollY;
    api("program_edit", segment, "clear", i);
    if (!event) writeSave();
    programScreen(segment, back);
    window.scrollTo(0, y);
  });
  dragToReorder(document.getElementById("program"), (from, to) => {
    const y = window.scrollY;
    api("program_edit", segment, "move", from, null, to);
    if (!event) writeSave();
    programScreen(segment, back);
    window.scrollTo(0, y);
  });
}

// Reorder rows with a finger or the mouse: at once on the handle, after a short
// hold anywhere else on the row (so the page can still be scrolled).
const HOLD_MS = 300, EDGE = 90;
function dragToReorder(list, moved) {
  const rows = [...list.children];
  let drag = null, hold = null;

  const start = (row, y) => {
    const tops = rows.map(r => r.offsetTop), from = rows.indexOf(row);
    const gap = rows.length > 1 ? tops[1] - tops[0] - rows[0].offsetHeight : 0;
    drag = { row, from, to: from, y, page: window.scrollY, last: y, tops, size: row.offsetHeight + gap };
    row.classList.add("dragging");
    list.classList.add("sorting");
    if (navigator.vibrate) navigator.vibrate(15);
    drag.timer = setInterval(() => {  // near the edge of the screen, scroll along
      const step = drag.last < Math.min(EDGE, drag.y - 10) ? -8 : drag.last > Math.max(window.innerHeight - EDGE, drag.y + 10) ? 8 : 0;
      if (step) { window.scrollBy(0, step); place(drag.last); }
    }, 16);
  };
  const place = y => {
    drag.last = y;
    const shift = y - drag.y + window.scrollY - drag.page;
    drag.row.style.transform = `translateY(${shift}px)`;
    // A row makes room once the leading edge of the dragged one passes its middle.
    const top = drag.tops[drag.from] + shift, bottom = top + drag.row.offsetHeight;
    drag.to = rows.reduce((n, r, i) => {
      const middle = drag.tops[i] + r.offsetHeight / 2;
      return n + (i < drag.from && middle < top || i > drag.from && middle < bottom ? 1 : 0);
    }, 0);
    rows.forEach((r, i) => {
      if (r === drag.row) return;
      const by = i > drag.from && i <= drag.to ? -drag.size : i < drag.from && i >= drag.to ? drag.size : 0;
      r.style.transform = by ? `translateY(${by}px)` : "";
    });
  };
  const stop = keep => {
    clearTimeout(hold); hold = null;
    if (!drag) return;
    const { from, to, timer } = drag;
    clearInterval(timer);
    rows.forEach(r => { r.style.transform = ""; r.classList.remove("dragging"); });
    list.classList.remove("sorting");
    drag = null;
    if (keep && to !== from) moved(from, to);
  };

  rows.forEach((row, i) => {
    const handle = row.querySelector(".handle");
    let down = null;
    row.addEventListener("pointerdown", e => {
      if (e.button || drag || e.target.closest(".link")) return;
      down = { x: e.clientX, y: e.clientY };
      const begin = () => { row.setPointerCapture(e.pointerId); start(row, down.y); };
      if (handle.contains(e.target)) begin(); else hold = setTimeout(begin, HOLD_MS);
    });
    row.addEventListener("pointermove", e => {
      if (drag) place(e.clientY);
      else if (hold && Math.hypot(e.clientX - down.x, e.clientY - down.y) > 8) { clearTimeout(hold); hold = null; }  // scrolling
    });
    row.addEventListener("pointerup", () => { try { stop(true); } catch (err) { showError(err); } });
    row.addEventListener("pointercancel", () => stop(false));
    row.addEventListener("touchmove", e => { if (drag) e.preventDefault(); }, { passive: false });
    row.addEventListener("contextmenu", e => e.preventDefault());
    handle.addEventListener("keydown", e => {
      const to = i + (e.key === "ArrowUp" ? -1 : e.key === "ArrowDown" ? 1 : 0);
      if (to === i || to < 0 || to >= rows.length) return;
      e.preventDefault();
      moved(i, to);
      document.querySelectorAll("#program .handle")[to].focus();
    });
  });
}

// Fill one place of the program. Only elements that belong there are offered.
function pickElement(segment, index, back, combo = null, picked = []) {
  const c = api("program_choices", segment, index, picked);
  const building = c.min_jumps > 1 || (combo && c.max_jumps > 1);
  const apply = code => { api("program_edit", segment, "set", index, code); if (back !== "competition") writeSave(); programScreen(segment, back); };
  if (building && picked.length >= c.max_jumps) return apply(picked.join("+"));
  render(`
    <div class="topbar"><button class="link" id="back">‹ Program</button><h3>${esc(c.place)}</h3></div>
    ${c.min_jumps === 1 && c.max_jumps > 1 ? `<div class="chips">
      <button class="chip" data-combo="" aria-pressed="${!building}">One jump</button>
      <button class="chip" data-combo="1" aria-pressed="${building}">Combination</button></div>` : ""}
    ${c.max_jumps === 1 && c.place_max > 1 ? `<p class="small muted">One jump only: the program already has all its combinations.</p>` : ""}
    ${building ? `<div class="card"><p>Combination: <b class="mono">${picked.length ? esc(picked.join("+")) : "pick the first jump"}</b></p>
      ${picked.length >= 2 ? `<button class="btn primary" id="use">Use ${esc(picked.join("+"))}</button>` : ""}
      ${picked.length ? `<button class="link" id="clear">Start again</button>` : ""}</div>` : ""}
    <p class="small muted">You can pick elements she hasn't learned yet, but they rarely land.</p>
    <div class="list">${elementRows(c.rows, () => true)}</div>`);
  on("back", () => programScreen(segment, back));
  onAll("[data-combo]", el => pickElement(segment, index, back, !!el.dataset.combo));
  on("use", () => apply(picked.join("+")));
  on("clear", () => pickElement(segment, index, back, combo));
  onAll(".item", el => building ? pickElement(segment, index, back, true, picked.concat(el.dataset.code)) : apply(el.dataset.code));
}

// ------------------------------------------------------------------ competition: the pad mini-game

const side = b => b[0];

const Competition = {
  mode: "career",
  st: null,     // the element being skated

  start(view, mode) {
    this.mode = mode;
    this.dispatch(view);
  },

  dispatch(view) {
    if (view.segment_start) return this.segmentIntro(view);
    if (view.type === "element") return this.element(view);
    if (view.type === "segment_done") return this.sheet(view);
    if (view.type === "competition_done") return this.done(view);
    throw new Error(`Unexpected step: ${view.type}`);
  },

  segmentIntro(view) {
    const s = view.segment_start;
    render(`
      <h3>${esc(s.event)}</h3>
      <h2>${esc(s.name)}</h2>
      <p class="small muted">${esc(title(s.category))} category</p>
      <div class="card">
        <p>Condition: <b>${esc(s.condition)}</b> (${s.condition_mod >= 0 ? "+" : ""}${s.condition_mod} consistency)${s.feeling === "sharp" ? ". She feels <b>sharp</b> today." : s.feeling === "off" ? ". She feels a little <b>off</b> today." : ""}</p>
        <p class="small muted">Each element: tap Ready, then hit the buttons shown. A + means both thumbs at once. Her buttons stay the same until you change the program. In a combination, a late or shaky jump makes the next one less consistent, and after a shaky one you get Plan B. Jumps she didn't plan are less consistent.</p>
        <p class="small">Mentality <b>${s.mentality}</b>, this event asks for <b>${s.mentality_needed}</b>.${s.mentality < s.mentality_needed ? ` <span class="loss">The stage is big for her: she will be less consistent.</span>` : ""}</p>
        ${s.carried ? `<p class="small">${s.carried > 0 ? "Better" : "Worse"} than expected in the short program: <b class="${s.carried > 0 ? "gain" : "loss"}">${s.carried > 0 ? "+" : "−"}${Math.abs(s.carried).toFixed(2)}</b> on each component.</p>` : ""}
        ${s.nerves ? `<p class="small">${s.nerves === "nervous" ? "She is <b>nervous</b>: expect more buttons to change or hide. Mental training and good competitions make her calmer." : "She is <b>calm</b>: fewer buttons will change or hide."}</p>` : ""}
      </div>
      <button class="btn primary" id="go">Start the ${esc(s.name.toLowerCase())}</button>`);
    on("go", () => this.element(Object.assign({}, view, { segment_start: null })));
  },

  // -- one element
  element(view) {
    const st = this.st = {
      view, kind: view.kind, label: view.label, planned: view.planned,
      parts: view.planned.map(t => this.part(t)),
      j: 0, i: 0, live: false, finished: false, covered: true, total: view.planned.reduce((a, t) => a + t.time_limit, 0),
      deadline: 0, partStart: 0, pending: null, decide: null, notes: [], lastLines: [], result: null,
      attempt: api("answer", {}),  // the engine's first request: skate jump 0
    };
    render(this.stageHtml(), true);
    this.bindPad();
    this.draw();
  },

  // One jump or element to play; its buttons and what changes on the way come from pad.py.
  part(t) {
    return { code: t.code, task: t, steps: t.steps.map(btns => ({ btns })), changes: t.changes, hidden: t.hidden, done: [], errors: 0, outcome: null };
  },

  hiddenHint(parts) {
    const has = kind => parts.some(p => p.hidden && p.hidden.kind === kind);
    return (has("memorize") ? `<p class="surprise">Memorize the marked buttons: they go dark after the first press!</p>` : "")
      + (has("guess") ? `<p class="surprise">One button stays hidden. Its color is the thumb: guess!</p>` : "");
  },

  stageHtml() {
    const st = this.st;
    const bv = st.planned.length > 1 ? st.planned.map(t => t.code).join(" + ") : "";
    return `
      <div class="topbar"><h3>Element ${st.view.number}</h3><span class="mono small muted">${st.planned.map(t => `${Math.round(t.consistency)}%`).join(" / ")} consistency</span></div>
      <section class="stage" id="stage">
        <div class="el-head"><div><div class="el-code">${esc(st.label)}</div><div class="muted small" id="partline">${esc(bv)}</div></div>
          <div class="el-meta" id="meta">${st.total.toFixed(1)}s</div></div>
        <div class="timer"><div class="bar"><div class="fill" id="fill"></div></div><div class="secs" id="secs">${st.total.toFixed(1)}s</div></div>
        <div class="parts${st.parts.reduce((n, p) => n + p.steps.length, 0) > 12 ? " many" : ""}" id="parts"></div>
        <div class="feedback" id="feedback">${st.view.bonus ? `<p class="small">Second-half bonus: base value ×1.1</p>` : ""}${st.view.makeup ? `<p class="surprise">Land it clean and you can tag on a missing jump.</p>` : ""}${this.hiddenHint(st.parts)}</div>
        <div class="overlay" id="overlay" hidden></div>
      </section>
      <div class="thumbs"><span>Left thumb</span><span>Right thumb</span></div>
      <div class="padwrap">
        <button class="cover" id="cover">Ready<small>The sequence appears when you tap</small></button>
        <div class="pad" id="pad">
          <div class="col L"><button data-btn="L1">W</button><button data-btn="L2">S</button><button data-btn="L3">X</button></div>
          <div class="col R"><button data-btn="R1">O</button><button data-btn="R2">L</button><button data-btn="R3">.</button></div>
        </div>
      </div>`;
  },

  draw() {
    const st = this.st, box = document.getElementById("parts");
    if (!box) return;
    box.innerHTML = st.parts.map((p, j) => {
      const label = st.parts.length > 1 || p.outcome ? `${p.code}${p.outcome ? " · " + p.outcome : st.covered ? " · hidden until Ready" : ""}` : (st.covered ? "Hidden until Ready" : "Sequence");
      const steps = p.steps.map((s, i) => {
        const cls = ["step"];
        if (st.covered) cls.push("covered");
        else if (s.btns.length > 1 && this.hiding(p, i) !== "dark") cls.push("chord");
        if (st.live && !st.decide && j === st.j && i === st.i) cls.push("current");
        if (p.done[i] === true) cls.push("ok"); else if (p.done[i] === false) cls.push("miss");
        if (s.changed && p.done[i] === undefined) cls.push("changed");
        const hidden = this.hiding(p, i);
        if (hidden) cls.push(hidden);
        const dark = st.covered || hidden === "dark" || hidden === "guess";
        if (dark && hidden) cls.push(...(hidden === "guess" ? [side(s.btns[0])] : []));
        const dots = ["L1", "R1", "L2", "R2", "L3", "R3"].map(b => `<span class="dot ${side(b)}${!dark && s.btns.includes(b) ? " on" : ""}"></span>`).join("");
        return `<div class="${cls.join(" ")}">${dots}</div>`;
      }).join("");
      return `<div><div class="part-label">${esc(label)}</div><div class="steps">${steps}</div></div>`;
    }).join("");
    document.querySelectorAll(".pad button").forEach(b => b.classList.remove("target"));
    const p = st.parts[st.j], cur = st.live && !st.decide && p && p.steps[st.i];
    if (cur && !["dark", "guess"].includes(this.hiding(p, st.i))) cur.btns.forEach(b => document.querySelector(`[data-btn="${b}"]`).classList.add("target"));
  },

  // How a button is hidden now: "memo" (marked, still to see), "dark", "guess", or "" (not, or already pressed).
  hiding(p, i) {
    if (!p.hidden || !p.hidden.steps.includes(i) || p.done[i] !== undefined) return "";
    return p.hidden.kind === "guess" ? "guess" : p.done.length ? "dark" : "memo";
  },

  bindPad() {
    document.querySelectorAll(".pad button").forEach(el => {
      el.addEventListener("pointerdown", e => { e.preventDefault(); this.press(el.dataset.btn); });
      el.addEventListener("contextmenu", e => e.preventDefault());
    });
    on("cover", () => this.coverTapped());
  },

  coverTapped() {
    const st = this.st;
    if (st.finished) return this.next();
    if (!st.live) this.go();
  },

  // Ready: reveal the sequence and start the clock (one clock for a whole combination)
  go() {
    const st = this.st;
    st.covered = false; st.live = true;
    st.start = performance.now();
    st.deadline = st.start + st.total * 1000;
    document.getElementById("cover").hidden = true;
    this.beginAttempt(st.attempt);
    const tick = now => {
      if (this.st !== st || !st.live) return;
      const left = (st.deadline - now) / 1000;
      const f = Math.max(0, Math.min(1, left / st.total));
      const fill = document.getElementById("fill");
      fill.style.transform = `scaleX(${f})`;
      fill.style.background = f > 0.5 ? "var(--good)" : f > 0.25 ? "var(--warn)" : "var(--bad)";
      document.getElementById("secs").textContent = `${Math.max(0, left).toFixed(1)}s`;
      if (st.pending && now > st.pending.until) { st.pending = null; this.mark(false); }
      if (st.decide) {
        const end = Math.min(st.decide.until, st.deadline);
        const el = document.getElementById("decide-left");
        if (el) el.textContent = `${Math.max(0, (end - now) / 1000).toFixed(1)}s`;
        if (now >= end) this.choose(null);
      } else if (left <= 0) {
        return this.timeUp();
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  },

  beginAttempt(req) {
    const st = this.st;
    st.j = req.j; st.i = 0;
    st.deadline += req.deadline_shift * 1000;
    st.total += req.deadline_shift;
    st.partStart = performance.now();
    const p = st.parts[st.j];
    p.flow = req.flow;
    const flow = Math.round(req.flow);
    document.getElementById("partline").innerHTML = esc(req.task.part || "")
      + (flow ? ` · <span class="${flow < 0 ? "slip" : ""}">${Math.round(req.task.consistency)}% (${flow > 0 ? "+" : "−"}${Math.abs(flow)})</span>` : "");
    this.draw();
  },

  press(btn) {
    const el = document.querySelector(`[data-btn="${btn}"]`);
    if (el) { el.classList.add("hit"); setTimeout(() => el.classList.remove("hit"), 110); }
    const st = this.st;
    if (!st || !st.live || st.decide) return;
    const step = st.parts[st.j].steps[st.i];
    if (step.btns.length === 1) return this.mark(btn === step.btns[0]);
    if (!st.pending) {  // both thumbs: the first one opens a short window for the second, right or wrong, so a slip is one mistake
      st.pending = { btn, until: performance.now() + CHORD_MS };
    } else {
      const ok = step.btns.includes(btn) && step.btns.includes(st.pending.btn) && btn !== st.pending.btn;
      st.pending = null; this.mark(ok);
    }
  },

  mark(ok) {
    const st = this.st, p = st.parts[st.j];
    p.done[st.i] = ok;
    if (!ok) p.errors++;
    st.i++;
    const change = p.changes.find(c => c.after === st.i);  // a surprise: the step after next changes
    if (change) {
      p.steps[change.step] = { btns: change.btns, changed: true };
      this.say(`<p class="surprise">A button ahead changed!</p>`);
    }
    if (st.i >= p.steps.length) return this.partDone(false);
    this.draw();
  },

  partDone(timedOut) {
    const st = this.st, p = st.parts[st.j];
    const elapsed = (performance.now() - st.partStart) / 1000;
    st.pending = null;
    const reply = api("answer", { errors: p.errors, elapsed, timed_out: timedOut });
    this.handle(reply);
  },

  timeUp() { this.partDone(true); },

  // what the engine says after each jump
  handle(reply) {
    const st = this.st;
    if (reply.last) this.showLanding(reply.last);
    if (reply.type === "attempt") return this.beginAttempt(reply);
    if (reply.type === "decide") return this.openDecide(reply);
    if (reply.type === "element_done") return this.elementDone(reply);
    throw new Error(`Unexpected step during an element: ${reply.type}`);
  },

  showLanding(last) {
    const st = this.st, p = st.parts.find(x => x.code === last.code && !x.outcome) || st.parts[st.j];
    p.outcome = last.outcome.toLowerCase();
    const flow = p.flow ? ` <span class="muted">(flow ${p.flow > 0 ? "+" : ""}${Math.round(p.flow)})</span>` : "";
    let line = `<p><b>${esc(last.code)}</b> <span class="${OUTCOME_CLASS[last.typed_id]}">${esc(last.typed)}</span> <span class="muted">(${esc(last.note)})</span>${flow}</p>`;
    if (last.slip) line += `<p class="slip">…but ${esc(last.slip)}! → <span class="${OUTCOME_CLASS[last.outcome_id]}">${esc(last.outcome)}</span></p>`;
    this.say(line);
    this.draw();
  },

  say(html) {
    const fb = document.getElementById("feedback");
    if (fb) fb.insertAdjacentHTML("beforeend", html);
  },

  // Plan B or tag-on: choose while the clock keeps running
  openDecide(req) {
    const st = this.st;
    st.decide = { req, until: performance.now() + req.seconds * 1000 };
    const ov = document.getElementById("overlay");
    const text = req.kind === "rescue" ? `${esc(req.landing)} landing. Plan B?` : "Clean! Tag on the missing jump?";
    ov.innerHTML = `
      <div class="row"><b>${text}</b><span class="mono" id="decide-left" style="color:var(--warn)">${req.seconds.toFixed(1)}s</span></div>
      <div class="choices">${req.options.map(o => `<button class="choice" data-choice="${o.id}">${esc(title(o.label))}<small class="keyhint">${esc(o.key)}</small></button>`).join("")}</div>`;
    ov.hidden = false;
    ov.querySelectorAll(".choice").forEach(b => b.addEventListener("pointerdown", e => { e.preventDefault(); this.choose(b.dataset.choice); }));
    this.draw();
  },

  choose(choice) {
    const st = this.st;
    if (!st.decide) return;
    const req = st.decide.req;
    st.decide = null;
    document.getElementById("overlay").hidden = true;
    const reply = api("answer", choice ? { choice } : {});
    // the plan may have changed: a doubled jump, a skipped rest, a tag-on
    st.deadline += reply.planned_shift * 1000;
    st.total += reply.planned_shift;
    const planned = reply.planned;
    st.parts = st.parts.slice(0, planned.length);
    planned.forEach((t, k) => {
      if (!st.parts[k] || st.parts[k].code !== t.code) {
        st.parts[k] = this.part(t);
        this.say(this.hiddenHint([st.parts[k]]));
      }
    });
    const opt = req.options.find(o => o.id === reply.choice);
    if (opt && reply.choice !== "go" && reply.choice !== "no") this.say(`<p class="surprise">${req.kind === "rescue" ? "Plan B" : "Tag-on"}: ${esc(opt.label)}</p>`);
    this.handle(reply);
  },

  elementDone(r) {
    const st = this.st;
    st.live = false; st.finished = true; st.result = r;
    const outcome = r.outcome === "under-rotated" && st.kind !== "jump" ? "lost level" : r.outcome;
    this.say(`
      <p class="verdict ${OUTCOME_CLASS[r.outcome]}">${esc(title(outcome))}</p>
      <p class="mono">${esc(r.executed)} ${esc(r.info)} · BV ${r.base.toFixed(2)} · GOE ${r.goe > 0 ? "+" : ""}${r.goe} · <b>${r.score.toFixed(2)}</b></p>${r.notes.map(n => `<p class="small ${/[*]|\+REP/.test(r.executed + r.info) ? "loss" : "muted"}">${esc(n)}</p>`).join("")}`);
    const cover = document.getElementById("cover");
    cover.innerHTML = "Next element<small>Tap to continue</small>";
    cover.hidden = false;
    this.draw();
  },

  next() {
    this.dispatch(api("answer", {}));
  },

  // -- after a segment
  sheet(v) {
    const rows = v.elements.map(e => {
      const info = e.info.split(" ").filter(x => !/^(q|<+)$/.test(x)).join(" ");  // the call is already behind the jump
      return `<tr><td class="l">${e.number}</td><td class="l">${esc(e.executed)} ${esc(info)}${e.notes.map(n => `<br><small class="note ${/[*]|\+REP/.test(e.executed + e.info) ? "loss" : ""}">${esc(n)}</small>`).join("")}</td><td>${e.base.toFixed(2)}${e.bonus ? " x" : ""}</td><td>${e.goe > 0 ? "+" : ""}${e.goe}</td><td>${e.score.toFixed(2)}</td></tr>`;
    }).join("");
    const comps = Object.entries(v.components).map(([k, m]) => `<tr><td class="l">${esc(k)}</td><td>${m.toFixed(2)}</td></tr>`).join("");
    const deds = Object.entries(v.deductions).map(([k, d]) => `<tr><td class="l">${esc(k)}</td><td>−${d.toFixed(2)}</td></tr>`).join("");
    render(`
      <h3>Judges' details</h3>
      <h2>${esc(v.name)}: ${v.total.toFixed(2)}</h2>
      ${v.rule_violations && v.rule_violations.length ? `<div class="banner"><b>Missing from the program</b><br>${v.rule_violations.map(esc).join("<br>")}</div>` : ""}
      <div class="card scroll"><table>
        <tr><th class="l">#</th><th class="l">Element</th><th>Base</th><th>GOE</th><th>Score</th></tr>${rows}
        <tr><td class="l" colspan="4">TES</td><td><b>${v.tes.toFixed(2)}</b></td></tr></table>${v.elements.some(e => e.notes.length) ? `<p class="small muted">* = no value · +REP = 80% of the base value</p>` : ""}${v.elements.some(e => e.bonus) ? `<p class="small muted">x = second-half bonus</p>` : ""}</div>
      <div class="card"><table><tr><th class="l">Components (×${v.pcs_factor})</th><th></th></tr>${comps}
        <tr><td class="l">PCS</td><td><b>${v.pcs.toFixed(2)}</b></td></tr>${Object.entries(v.bonuses).map(([k, b]) => `<tr><td class="l">Bonus: ${esc(k)}</td><td>+${b.toFixed(2)}</td></tr>`).join("")}${deds}</table>${v.carried ? `<p class="small muted">Short program result: ${v.carried > 0 ? "+" : "−"}${Math.abs(v.carried).toFixed(2)} on each component</p>` : ""}</div>
      ${this.standings(v.standings, v.segment)}
      ${v.segment === "short" ? `<button class="btn" id="adjust">Change the free skate<small>For this competition only</small></button>` : ""}
      <button class="btn primary" id="continue">${v.segment === "short" ? "On to the free skate" : "Final results"}</button>`);
    if (v.segment === "short") this.short = v;
    on("adjust", () => { programScreen("free", "competition"); window.scrollTo(0, 0); });
    on("continue", () => this.dispatch(api("next_segment")));
  },

  standings(rows, after) {
    const top = rows.filter((r, i) => i < 8 || r.you);
    const sp = rows.some(r => r.short !== null && r.short !== undefined);  // Novice: free skate only
    const scored = (score, place) => `<td>${(score || 0).toFixed(2)}${after !== "short" && place ? `<br><span class="small muted">${ordinal(place)}</span>` : ""}</td>`;
    return `<div class="card scroll"><h3>${after === "short" ? "After the short program" : "Final results"}</h3><table>
      <tr><th class="l">Pl</th><th class="l">Skater</th>${sp ? "<th>SP</th>" : ""}${after === "short" ? "" : `${sp ? "<th>FS</th>" : ""}<th>Total</th>`}</tr>
      ${top.map(r => `<tr class="${r.you ? "you" : ""}"><td class="l">${r.place}</td><td class="l">${esc(r.name)}${r.met ? `<br><span class="small muted">met ${r.met}×, you led ${r.ahead}</span>` : ""}</td>${sp ? scored(r.short, r.short_place) : ""}${after === "short" ? "" : `${sp ? scored(r.free, r.free_place) : ""}<td>${r.total.toFixed(2)}</td>`}</tr>`).join("")}
    </table></div>`;
  },

  done(v) {
    const you = v.standings.find(r => r.you);
    if (this.mode === "career") writeSave();
    render(`
      <h3>${esc(v.event)}</h3>
      <h2>${v.place === 1 ? "Gold!" : v.place <= 3 ? "On the podium!" : "Final placing"}</h2>
      <div class="card"><p class="el-code">${v.place} <span class="muted small">of ${v.of}</span></p><p class="mono">Total ${v.total.toFixed(2)}</p>${you.short_place ? `<p class="small">Short program ${ordinal(you.short_place)} · Free skate ${ordinal(you.free_place)}</p>` : ""}</div>
      ${v.earned && v.earned.length ? `<div class="banner">${v.earned.map(esc).join("<br>")}</div>` : ""}
      ${this.standings(v.standings, "free")}
      <button class="btn primary" id="back">${this.mode === "career" ? "Back to the week" : "Back to the start"}</button>`);
    on("back", () => (this.mode === "career" ? weekScreen(v.week) : startScreen()));
  },
};

// Zoom lock while skating. iPhones ignore user-scalable=no and take two quick
// thumbs for a pinch. A page that is already enlarged can still be pinched back.
const zoomLocked = () => main.classList.contains("fixed") && (window.visualViewport?.scale ?? 1) <= 1.01;
for (const type of ["touchstart", "touchmove"]) {
  document.addEventListener(type, e => { if (e.touches.length > 1 && e.cancelable && zoomLocked()) e.preventDefault(); }, { passive: false });
}
for (const type of ["gesturestart", "gesturechange", "dblclick"]) {
  document.addEventListener(type, e => { if (zoomLocked()) e.preventDefault(); }, { passive: false });
}

// keyboard: the pad keys, Space for Ready / Go, D and S (or N) for Plan B
document.addEventListener("keydown", e => {
  if (e.repeat || e.metaKey || e.ctrlKey || e.altKey) return;
  const st = Competition.st, k = e.key.toLowerCase();
  if (!st || !document.getElementById("pad")) return;
  try {
    if (st.decide) {
      const opts = st.decide.req.options;
      if (k === " " || k === "enter") { e.preventDefault(); Competition.choose(opts[0].id); }
      else { const o = opts.find(x => x.key.toLowerCase() === k); if (o) Competition.choose(o.id); }
      return;
    }
    if ((k === " " || k === "enter") && (!st.live)) { e.preventDefault(); Competition.coverTapped(); return; }
    if (KEYS[k]) { e.preventDefault(); Competition.press(KEYS[k]); }
  } catch (err) { showError(err); }
});

boot();
