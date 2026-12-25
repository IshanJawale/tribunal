// The run page. Model text is only ever set with textContent (C17).
"use strict";

const STATE = {
  waiting: "Waiting",
  working: "Working",
  ok: "",
  failed: "Failed",
  not_run: "Not run, because an advocate failed",
};

const FIRE = { waiting: "Waiting", working: "At work", ok: "Done", failed: "Failed", not_run: "Not run" };

const $ = (selector) => document.querySelector(selector);
const seatEl = (roleId) => document.querySelector(`.seat[data-role="${CSS.escape(roleId)}"]`);

function el(tag, text, className) {
  const node = document.createElement(tag);
  if (text !== undefined) node.textContent = text;
  if (className) node.className = className;
  return node;
}

function setState(roleId, status, label) {
  const node = seatEl(roleId);
  if (!node) return;
  node.dataset.status = status;
  node.querySelector(".state").textContent = label ?? STATE[status];
  const fire = document.querySelector(`.fire[data-fire="${CSS.escape(roleId)}"]`);
  if (fire) {
    fire.dataset.status = status;
    fire.querySelector(".lit").textContent = FIRE[status];
  }
  // The scene learns only this: never a verdict (C29).
  document.dispatchEvent(new CustomEvent("tribunal:seat", { detail: { role: roleId, status } }));
}

function section(body, title, content) {
  body.append(el("h4", title));
  if (Array.isArray(content)) {
    const list = el(content.length > 1 ? "ol" : "ul");
    content.forEach((item) => list.append(el("li", item)));
    body.append(list);
  } else {
    body.append(el("p", content));
  }
}

function fillSeat(seat) {
  const node = seatEl(seat.role_id);
  if (!node) return;
  const body = node.querySelector(".body");
  body.replaceChildren();
  setState(seat.role_id, seat.status);
  if (seat.status === "failed") {
    body.append(el("p", "No output. " + (seat.failure || ""), "failure"));
    return;
  }
  if (seat.status !== "ok") return;
  const out = seat.output;
  if ("verdict" in out) {
    body.append(el("p", out.verdict, "verdict"));
    section(body, "Main principle", out.main_principle);
    section(body, "Reasons", out.reasons);
    section(body, "Strongest objection", out.strongest_objection.point);
    section(body, "Answer", out.strongest_objection.answer);
    section(body, "What could flip it", out.doubt);
  } else {
    section(body, "Position", out.position);
    section(body, "Argument", out.argument);
    section(body, "Strongest point against", out.strongest_point_against.point);
    section(body, "Answer", out.strongest_point_against.answer);
    section(body, "Doubt", out.doubt);
    section(body, "Closing", out.closing);
  }
}

function money(value) {
  if (value === null || value === undefined) return "unknown";
  if (value === 0) return "$0.00";
  return "$" + value.toFixed(value < 0.01 ? 5 : 3);
}

function count(value) {
  return value === null || value === undefined ? "unknown" : value.toLocaleString();
}

function showBudget(budget) {
  const rows = $("#budget tbody");
  rows.replaceChildren();
  for (const role of budget.roles) {
    const row = el("tr");
    const name = seatEl(role.role_id)?.querySelector("h3")?.textContent || role.role_id;
    row.append(el("td", name), el("td", role.models.join(", ")), el("td", String(role.calls)), el("td", count(role.prompt_tokens)),
      el("td", count(role.completion_tokens)), el("td", money(role.cost_usd)));
    const labels = document.querySelectorAll("#budget thead th");
    [...row.children].forEach((cell, i) => { cell.dataset.label = labels[i].textContent; });
    rows.append(row);
  }
  $("#total").textContent = money(budget.total_cost_usd);
  $("#budget").hidden = false;
}

// choose: pick a version. running: the fires. done: the way to the rulings.
function phase(name) {
  $("#hearing").dataset.phase = name;
}

// Point the reader to the rulings, or to the first seat that failed if there are none.
function finish() {
  const ruled = document.querySelector('.seat.judge[data-status="ok"]');
  const failed = document.querySelector('.seat[data-status="failed"]');
  const link = $("#onward");
  link.textContent = ruled ? "Read the rulings" : "See what failed";
  link.hash = ruled || !failed ? "rulings" : failed.closest("section").id;
  phase("done");
  if (document.documentElement.classList.contains("at-hearing")) $(".herald").scrollIntoView({ block: "nearest" });
}

function say(text, bad = false) {
  const status = $("#status");
  status.textContent = text;
  status.classList.toggle("bad", bad);
}

const VERSION = {
  1: "Version 1: one model in all 7 seats.",
  2: "Version 2: a different model in each seat.",
};

// The run on the page keeps its own label, whatever is selected for the next one (C27).
function showVersion(version, seats) {
  $("#run-version").textContent = version ? VERSION[version] : "";
  $("#run-version").hidden = !version;
  document.querySelectorAll(".seat .model").forEach((node) => { node.textContent = ""; });
  seats.forEach((s) => { seatEl(s.role_id).querySelector(".model").textContent = s.model; });
}

const FINAL = {
  complete: ["All three judges have ruled. Read each ruling and decide for yourself.", false],
  incomplete: ["Not every judge could rule. The failed seats are marked; the rulings shown stand alone.", true],
  failed: ["This run failed, so there is no verdict. The marked seats show why.", true],
};

async function startHearing() {
  let sheet;
  try {
    sheet = JSON.parse($("#sheet").value);
  } catch {
    $("#edit").open = true;
    say("The edited charge sheet is not valid JSON.", true);
    return;
  }
  const button = $("#start");
  button.disabled = true;
  document.querySelectorAll(".seat").forEach((node) => {
    node.querySelector(".body").replaceChildren();
    setState(node.dataset.role, "waiting");
  });
  $("#budget").hidden = true;
  phase("running");
  $("#hearing").scrollIntoView({ block: "center" });
  $("#status").focus({ preventScroll: true }); // the start button is about to go
  showVersion(null, []);
  const version = $('input[name="version"]:checked').value;
  const started = Date.now();
  let advocatesLeft = 4;
  let finished = false;
  let accepted = false;
  const tick = setInterval(() => {
    if (!finished) say(`The hearing is running: ${Math.round((Date.now() - started) / 1000)} s.`);
  }, 1000);
  say("Starting the hearing.");
  try {
    const response = await fetch(`/api/runs?version=${version}`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(sheet),
    });
    if (!response.ok) {
      const answer = await response.json().catch(() => ({}));
      throw new Error(answer.error || `The server refused the run (HTTP ${response.status}).`);
    }
    const reader = response.body.pipeThrough(new TextDecoderStream()).getReader();
    let buffer = "";
    for (;;) {
      const { value, done } = await reader.read();
      if (done) break;
      buffer += value;
      const lines = buffer.split("\n");
      buffer = lines.pop();
      for (const line of lines.filter(Boolean)) {
        const event = JSON.parse(line);
        if (event.event === "started") {
          accepted = true;
          showVersion(event.version, event.seats);
          event.seats.filter((s) => s.kind === "advocate").forEach((s) => setState(s.role_id, "working"));
          event.seats.filter((s) => s.kind === "judge").forEach((s) =>
            setState(s.role_id, "waiting", "Waiting for all four arguments"));
        } else if (event.event === "seat") {
          fillSeat(event.seat);
          if (event.seat.output && "position" in event.seat.output) advocatesLeft -= 1;
          if (advocatesLeft === 0) {
            document.querySelectorAll('.seat.judge[data-status="waiting"]').forEach((node) =>
              setState(node.dataset.role, "working"));
          }
        } else if (event.event === "finished") {
          finished = true;
          showBudget(event.budget);
          say(...FINAL[event.result.status]);
        } else if (event.event === "error") {
          throw new Error(event.error);
        }
      }
    }
    if (!finished) throw new Error("The connection closed before the run finished.");
  } catch (error) {
    finished = true;
    document.querySelectorAll('.seat[data-status="waiting"], .seat[data-status="working"]').forEach(
      (node) => setState(node.dataset.role, "failed", "Stopped before it finished"));
    say(`${error.message} No verdict was produced.`, true);
    if (!accepted) phase("choose"); // refused before it began: let the user fix it
  } finally {
    clearInterval(tick);
    button.disabled = false;
    if (accepted) finish();
  }
}

// Set the case's first question large and whatever follows it smaller.
function setQuestion() {
  const title = $("#question-title");
  const text = title.textContent;
  const end = text.indexOf("?") + 1;
  if (!end || !text.slice(end).trim()) return;
  title.replaceChildren(text.slice(0, end) + " ", el("span", text.slice(end).trim(), "rest"));
}

// The banners lean towards the pointer.
function lean(banner) {
  banner.addEventListener("pointermove", (e) => {
    const box = banner.getBoundingClientRect();
    banner.style.setProperty("--ry", `${((e.clientX - box.left) / box.width - 0.5) * 16}deg`);
    banner.style.setProperty("--rx", `${(0.5 - (e.clientY - box.top) / box.height) * 14}deg`);
  });
  banner.addEventListener("pointerleave", () => {
    banner.style.removeProperty("--rx");
    banner.style.removeProperty("--ry");
  });
}

// Darken the hall behind long reading, and name the fires only while they are in view.
function watchScroll() {
  const hearing = $("#hearing");
  const veil = $(".veil");
  const look = () => {
    const box = hearing.getBoundingClientRect();
    const past = Math.min(1, Math.max(0, 1 - box.bottom / innerHeight));
    veil.style.setProperty("--dim", (past * 0.5).toFixed(3));
    document.documentElement.classList.toggle("at-hearing", box.top < innerHeight * 0.35 && box.bottom > innerHeight * 0.7);
  };
  addEventListener("scroll", look, { passive: true });
  addEventListener("resize", look);
  look();
}

document.addEventListener("DOMContentLoaded", () => {
  setQuestion();
  watchScroll();
  if (!matchMedia("(prefers-reduced-motion: reduce)").matches) document.querySelectorAll(".banner").forEach(lean);
  $("#start").addEventListener("click", startHearing);
  $("#again").addEventListener("click", () => {
    phase("choose");
    say("");
    $("#start").focus({ preventScroll: true });
  });
});
