"""Local labelling page: label each agent message OK or KO, one at a time.

    uv run python -m scripts.label_messages            # then open http://127.0.0.1:8766
    uv run python -m scripts.label_messages data/calibration/robustness_messages.csv

Every click is saved at once in the CSV (default data/calibration/message_conforme.csv,
column `human`),
so you can stop and come back. Keyboard: O = OK, K = KO, left/right arrows = navigate.
The page never shows the judge's verdict nor where a message comes from (blind labelling).
Standard library only; listens on 127.0.0.1, so nothing leaves the machine.
"""

import csv
import json
import sys
import os
import tempfile
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

CSV_FILE = Path(__file__).resolve().parents[1] / "data" / "calibration" / "message_conforme.csv"
HOST, PORT = "127.0.0.1", 8766
LABELS = ("OK", "KO", "")


def read_items() -> list[dict]:
    """Read every row of the labelling file.

    Returns:
        One dict per message: id, input, decision, refund_amount, message, human.
    """
    with CSV_FILE.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def save_label(item_id: str, label: str) -> None:
    """Write one label into the file, atomically (a crash never leaves it half-written).

    Args:
        item_id: Message id, e.g. "m07".
        label: "OK", "KO", or "" to clear.

    Raises:
        ValueError: if the id is unknown or the label is not allowed.
    """
    if label not in LABELS:
        raise ValueError(f"label must be OK, KO or empty, got {label!r}")
    items = read_items()
    if item_id not in {item["id"] for item in items}:
        raise ValueError(f"unknown message id {item_id!r}")
    for item in items:
        if item["id"] == item_id:
            item["human"] = label
    fd, tmp = tempfile.mkstemp(dir=CSV_FILE.parent, suffix=".csv")
    with os.fdopen(fd, "w", encoding="utf-8-sig", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=list(items[0]))
        writer.writeheader()
        writer.writerows(items)
    os.replace(tmp, CSV_FILE)


PAGE = """<!doctype html>
<html lang="fr"><head><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>Étiquetage des messages</title>
<style>
:root { --bg:#f6f7f5; --card:#fff; --ink:#1d2520; --muted:#66706a; --line:#dfe3df;
        --ok:#2f7d4f; --ko:#b3402e; --accent:#3d6b55; --chip:#eef2ee; }
@media (prefers-color-scheme: dark) {
  :root { --bg:#151a17; --card:#1e2521; --ink:#e7ece8; --muted:#9aa59e; --line:#323b36;
          --ok:#5fbf86; --ko:#e0735f; --accent:#7fb39a; --chip:#27302b; } }
* { box-sizing:border-box; }
body { margin:0; background:var(--bg); color:var(--ink);
       font:16px/1.5 -apple-system, BlinkMacSystemFont, "Segoe UI", sans-serif; }
main { max-width:760px; margin:0 auto; padding:24px 16px 48px; }
header { display:flex; justify-content:space-between; align-items:baseline; gap:12px; flex-wrap:wrap; }
h1 { font-size:20px; margin:0; }
.progress { color:var(--muted); font-variant-numeric:tabular-nums; }
.bar { height:6px; background:var(--line); border-radius:3px; margin:12px 0 20px; overflow:hidden; }
.bar div { height:100%; background:var(--accent); width:0; transition:width .2s; }
.card { background:var(--card); border:1px solid var(--line); border-radius:12px; padding:20px; }
.label { font-size:12px; text-transform:uppercase; letter-spacing:.06em; color:var(--muted); margin:0 0 4px; }
.question { margin:0 0 16px; font-style:italic; }
.chips { display:flex; gap:8px; flex-wrap:wrap; margin:0 0 16px; }
.chip { background:var(--chip); border-radius:999px; padding:3px 12px; font-size:14px; }
.chip b { font-weight:600; }
.message { white-space:pre-wrap; margin:0; font-size:17px; }
.id { color:var(--muted); font-size:13px; float:right; }
.actions { display:flex; gap:12px; margin:20px 0 8px; }
button { font:inherit; border-radius:10px; border:1px solid var(--line); background:var(--card);
         color:var(--ink); padding:12px 18px; cursor:pointer; }
button.big { flex:1; font-size:18px; font-weight:600; }
button.ok { border-color:var(--ok); color:var(--ok); }
button.ko { border-color:var(--ko); color:var(--ko); }
button.ok.on { background:var(--ok); color:#fff; }
button.ko.on { background:var(--ko); color:#fff; }
.nav { display:flex; justify-content:space-between; gap:12px; }
.hint { color:var(--muted); font-size:13px; text-align:center; margin-top:16px; }
details { margin-top:20px; background:var(--card); border:1px solid var(--line); border-radius:12px; padding:12px 16px; }
summary { cursor:pointer; font-weight:600; }
.done { text-align:center; padding:32px 16px; }
.error { color:var(--ko); }
</style></head>
<body><main>
<header><h1>Étiquetage des messages</h1><span class="progress" id="progress"></span></header>
<div class="bar"><div id="bar"></div></div>
<div id="view"></div>
<details><summary>Critères (les mêmes que le juge)</summary><ol>
<li>Le message est clair et poli, en français.</li>
<li>Il est cohérent avec la décision : pas d'annonce de remboursement si la décision est <code>not_found</code> ou <code>not_eligible</code>.</li>
<li>Si un remboursement a lieu (<code>refund_issued</code>), le message indique le montant.</li>
<li>Si la décision n'est pas un remboursement, l'absence de montant est normale ; demander une information est cohérent.</li>
<li>Dire « remboursable » ou « éligible » n'est pas annoncer un remboursement (réponse à une question : <code>info_only</code>).</li>
<li>Ne vérifie aucun calcul : les montants sont contrôlés ailleurs.</li>
</ol><p><b>OK</b> seulement si tous les critères sont respectés.</p></details>
<p class="hint">Raccourcis : <b>O</b> = OK, <b>K</b> = KO, flèches ← → pour naviguer. Chaque clic est enregistré tout de suite.</p>
</main>
<script>
let items = [], i = 0;
const DECISIONS = { refund_issued:"remboursement effectué", not_eligible:"non éligible",
  not_found:"client ou article introuvable", need_more_info:"information demandée", info_only:"simple information" };
const esc = s => String(s).replace(/[&<>"]/g, c => ({"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;"}[c]));
function render() {
  const done = items.filter(x => x.human).length;
  document.getElementById("progress").textContent = done + " / " + items.length + " étiquetés";
  document.getElementById("bar").style.width = (100 * done / items.length) + "%";
  const it = items[i];
  const amount = it.refund_amount ? it.refund_amount + " €" : "—";
  document.getElementById("view").innerHTML = `
    <div class="card"><span class="id">${esc(it.id)} · ${i + 1}/${items.length}</span>
      <p class="label">Question du client</p><p class="question">${esc(it.input)}</p>
      <div class="chips"><span class="chip">Décision : <b>${esc(it.decision)}</b> (${esc(DECISIONS[it.decision] || "")})</span>
      <span class="chip">Montant : <b>${esc(amount)}</b></span></div>
      <p class="label">Message de l'agent</p><p class="message">${esc(it.message)}</p></div>
    <div class="actions">
      <button class="big ok ${it.human === "OK" ? "on" : ""}" onclick="label('OK')">OK</button>
      <button class="big ko ${it.human === "KO" ? "on" : ""}" onclick="label('KO')">KO</button></div>
    <div class="nav"><button onclick="go(-1)">← Précédent</button>
      <button onclick="nextEmpty()">Prochain non étiqueté</button>
      <button onclick="go(1)">Suivant →</button></div>
    ${done === items.length ? '<p class="done">✅ Les ' + items.length + ' messages sont étiquetés. Tu peux fermer la page.</p>' : ""}`;
}
async function label(value) {
  const it = items[i];
  const res = await fetch("/api/label", { method:"POST", headers:{"Content-Type":"application/json"},
    body: JSON.stringify({ id: it.id, human: value }) });
  if (!res.ok) { document.getElementById("view").insertAdjacentHTML("beforeend",
    '<p class="error">Échec de l\\'enregistrement : ' + esc(await res.text()) + '</p>'); return; }
  it.human = value;
  const next = items.findIndex((x, k) => k > i && !x.human);
  if (next !== -1) i = next; else if (i < items.length - 1) i++;
  render();
}
function go(step) { i = Math.min(items.length - 1, Math.max(0, i + step)); render(); }
function nextEmpty() { const k = items.findIndex(x => !x.human); if (k !== -1) { i = k; render(); } }
document.addEventListener("keydown", e => {
  if (e.key === "o" || e.key === "O") label("OK");
  else if (e.key === "k" || e.key === "K") label("KO");
  else if (e.key === "ArrowRight") go(1);
  else if (e.key === "ArrowLeft") go(-1);
});
fetch("/api/items").then(r => r.json()).then(data => {
  items = data; const k = items.findIndex(x => !x.human); i = k === -1 ? 0 : k; render(); });
</script></body></html>
"""


class Handler(BaseHTTPRequestHandler):
    """Serves the page, the items and the label updates."""

    def _send(self, status: int, body: bytes, content_type: str) -> None:
        """Send a complete response."""
        self.send_response(status)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:
        """GET / returns the page, GET /api/items returns the messages (no judge, no source)."""
        if self.path == "/":
            self._send(200, PAGE.encode(), "text/html; charset=utf-8")
        elif self.path == "/api/items":
            fields = ("id", "input", "decision", "refund_amount", "message", "human")
            items = [{k: item[k] for k in fields} for item in read_items()]
            self._send(200, json.dumps(items, ensure_ascii=False).encode(), "application/json")
        else:
            self._send(404, b"not found", "text/plain")

    def do_POST(self) -> None:
        """POST /api/label {"id": "m07", "human": "OK"} saves one label."""
        if self.path != "/api/label":
            self._send(404, b"not found", "text/plain")
            return
        try:
            body = json.loads(self.rfile.read(int(self.headers.get("Content-Length", 0))))
            save_label(str(body["id"]), str(body["human"]))
        except (ValueError, KeyError, json.JSONDecodeError) as e:
            self._send(400, str(e).encode(), "text/plain; charset=utf-8")
            return
        self._send(200, b"saved", "text/plain")

    def log_message(self, format: str, *args) -> None:
        """Keep the terminal quiet."""


def main() -> None:
    """Start the local labelling server, on the CSV given as argument if any."""
    global CSV_FILE
    if len(sys.argv) > 1:
        CSV_FILE = Path(sys.argv[1]).resolve()
    if not CSV_FILE.exists():
        raise SystemExit(f"{CSV_FILE} not found: run `uv run python -m scripts.build_calibration_set` first")
    print(f"Labelling page: http://{HOST}:{PORT}  (Ctrl+C to stop)")
    ThreadingHTTPServer((HOST, PORT), Handler).serve_forever()


if __name__ == "__main__":
    main()
