"use strict";
const $ = id => document.getElementById(id);
const types = {web:"Web search", sample:"Sample notes", url:"Public URL", legacy:"Earlier session"};
const modes = {qwen:"Qwen 2.5", extractive:"Source excerpts", no_evidence:"No evidence", legacy:"Earlier answer"};
const kinds = {snippet:"Search snippet", page:"Fetched page", sample:"Sample note", legacy:"Earlier source"};
let current = null, controller = null, revision = 0;
function node(tag, text, cls) {
  const el = document.createElement(tag);
  if (text !== undefined) el.textContent = text;
  if (cls) el.className = cls;
  return el;
}
async function api(path, options = {}) {
  const result = await fetch("./" + path, options);
  const data = await result.json();
  if (!result.ok) throw new Error(typeof data.detail === "string" ? data.detail : "Check the question and URL, then retry.");
  return data;
}
function show(section) {
  for (const id of ["start","loading","result"]) $(id).hidden = id !== section;
  $("error").hidden = true;
  $("rail").classList.remove("open");
  $("menu").setAttribute("aria-expanded","false");
  window.scrollTo(0,0);
}
function showError(message) {
  $("error").textContent = message;
  $("error").hidden = false;
  $("error").scrollIntoView({block:"nearest"});
}
function updateForm() {
  const src = $("source").value;
  $("url").hidden = src !== "url";
  $("url").required = src === "url";
  $("limit").hidden = src !== "web";
  const hint = {sample:"Uses built-in study notes.",web:"Your query is sent to search providers.",url:"Reads a single public HTML page."}[src];
  $("hint").textContent = hint + ($("mode").value === "qwen" ? " First use downloads Qwen (~3.1 GB)." : " Excerpts use no language model.");
}
function reset(keep) {
  if (controller) controller.abort();
  revision++;
  show("start");
  if (!keep) {
    $("query").value = "";
    $("url").value = "";
    $("source").value = "web";
  }
  current = null;
  document.querySelectorAll("nav .active").forEach(b => b.classList.remove("active"));
  updateForm();
  $("query").focus();
}
async function historyList() {
  try {
    const rows = await api("sessions");
    const list = $("history");
    list.replaceChildren();
    if (!rows.length) list.append(node("p","Your saved questions will appear here."));
    for (const row of rows) {
      const btn = node("button",row.query);
      btn.title = row.query;
      if (row.id === current?.session_id) btn.classList.add("active");
      btn.onclick = async () => {
        controller?.abort();
        const ticket = ++revision;
        try {
          const data = await api("sessions/"+row.id);
          if (ticket === revision) render(data);
        } catch (e) { if (ticket === revision) { show("start"); showError(e.message); } }
      };
      list.append(btn);
    }
  } catch { $("history").textContent = "History unavailable."; }
}
function validLink(url) {
  try {
    const u = new URL(url);
    return ["https:","http:"].includes(u.protocol) && !u.username && !u.password ? u : null;
  } catch { return null; }
}
function render(report) {
  current = report;
  show("result");
  $("query").value = report.query;
  $("source").value = report.source === "legacy" ? "web" : report.source;
  if (report.source === "url") $("url").value = report.input_url || report.sources[0]?.url || "";
  if (report.mode === "qwen" || report.mode === "extractive") $("mode").value = report.mode;
  $("title").textContent = report.query;
  $("answer-label").textContent = modes[report.mode];
  $("warning").hidden = !report.warning;
  $("warning").textContent = report.warning || "";
  const n = report.sources.length;
  $("summary").replaceChildren(...[types[report.source], n+" source"+(n===1?"":"s"),
    new Date(report.created_at).toLocaleString(undefined,{dateStyle:"medium",timeStyle:"short"})].map(s=>node("span",s)));
  $("sources").replaceChildren();
  $("evidence-title").textContent = report.source === "sample" ? "Sample notes & further reading" : "Sources";
  $("expand").hidden = n === 0;
  $("expand").textContent = "Expand all";
  for (const item of report.sources) {
    const card = node("details");
    card.id = "passage-"+item.id;
    const link = validLink(item.url);
    const heading = node("summary","["+item.id+"] "+item.title);
    heading.append(node("small",[kinds[item.kind],link?.hostname,item.score == null ? "" : "Similarity "+item.score.toFixed(3)].filter(Boolean).join(" · ")));
    card.append(heading,node("p",item.excerpt));
    if (link) {
      const a = node("a",item.kind === "sample" ? "Further reading →" : "Open source →");
      a.href = link.href; a.target = "_blank"; a.rel = "noopener noreferrer";
      card.append(a);
    }
    $("sources").append(card);
  }
  $("answer").replaceChildren();
  for (const part of report.answer.split(/(\[\d+\])/g)) {
    const card = /^\[\d+\]$/.test(part) && $("passage-"+part.slice(1,-1));
    if (card && report.mode !== "legacy") {
      const b = node("button",part,"cite");
      b.setAttribute("aria-label","Read source "+part);
      b.onclick=()=>{card.open=true;card.scrollIntoView({block:"center"});card.querySelector("summary").focus({preventScroll:true});};
      $("answer").append(b);
    } else $("answer").append(document.createTextNode(part));
  }
  const stats = report.stats;
  $("trace").hidden = !Object.keys(stats).length;
  $("trace").open = false;
  $("metrics").textContent = [stats.documents+" documents considered",stats.pages+" pages read",
    stats.snippets+" snippets",stats.skipped+" skipped",stats.retrieval_ms+" ms search and retrieval",
    stats.generation_ms+" ms answer"].join(" · ");
  historyList();
}
$("composer").onsubmit = async event => {
  event.preventDefault();
  const query = $("query").value.trim(), source = $("source").value, mode = $("mode").value;
  if (query.length<3) return showError("Please enter at least three characters.");
  const payload = {query, mode, source, max_results:source === "web" ? Number($("count").value) : 5};
  if (source === "url") payload.url = $("url").value.trim();
  controller = new AbortController();
  const ticket = ++revision;
  show("loading");
  $("progress").textContent = mode === "qwen" ? "The first model download can take several minutes. CPU inference is slower." : "Finding the most relevant passages…";
  try {
    const report = await api("research",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify(payload),signal:controller.signal});
    if (ticket === revision) render(report);
  } catch(e) {
    if (ticket === revision) { show("start"); showError(e.message); }
  }
};
$("save").onclick = () => {
  const r = current;
  // Quote external text as literal Markdown code blocks, including arbitrary URLs.
  const quoted = s => String(s).split(/\r?\n/).map(line=>"    "+line).join("\n");
  const lines = ["# TraceNote research report",r.created_at+" · "+types[r.source]+" · "+modes[r.mode],"## Question",quoted(r.query)];
  if (r.warning) lines.push(quoted(r.warning));
  lines.push("## Answer",quoted(r.answer),"## Evidence");
  for (const s of r.sources) {
    lines.push("### ["+s.id+"] "+kinds[s.kind],quoted(s.title+"\n"+s.url+"\n\n"+s.excerpt));
  }
  const a = node("a");
  a.href = URL.createObjectURL(new Blob([lines.join("\n\n")],{type:"text/markdown;charset=utf-8"}));
  a.download = "tracenote-"+r.session_id+".md";
  a.click();
  setTimeout(()=>URL.revokeObjectURL(a.href),5000);
};
$("delete").onclick = async () => {
  if (!confirm("Delete this research session and its saved passages?")) return;
  try { await api("sessions/"+current.session_id,{method:"DELETE"}); reset(false); historyList(); }
  catch(e) { showError(e.message); }
};
$("expand").onclick = () => {
  const entries = [...document.querySelectorAll("#sources details")];
  const open = entries.some(e=>!e.open);
  entries.forEach(e=>{e.open=open;});
  $("expand").textContent = open ? "Collapse all" : "Expand all";
};
$("examples").onclick = event => {
  const button = event.target.closest("button");
  if (button) { $("query").value = button.dataset.q; $("source").value = "sample"; updateForm(); $("query").focus(); }
};
$("source").onchange = $("mode").onchange = updateForm;
$("menu").onclick = () => $("menu").setAttribute("aria-expanded",String($("rail").classList.toggle("open")));
$("help").onclick = () => $("info").showModal();
$("new").onclick = () => reset(false);
$("back").onclick = $("cancel").onclick = () => reset(true);
updateForm();
historyList();
api("health").then(data=>{
  $("status").textContent = "API online";
  $("dot").className = "ok";
  if (!current && !$("query").value) $("mode").value = data.qwen_dependencies ? data.default_mode : "extractive";
  updateForm();
}).catch(()=>{ $("status").textContent = "API offline"; });
