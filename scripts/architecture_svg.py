# Regenerate docs/architecture.svg: python3 scripts/architecture_svg.py docs/architecture.svg
"""Standalone architecture SVG for the README. Light and dark via prefers-color-scheme; no external assets."""
import sys

W, H = 1215, 770
ICONS = {
    "browser": '<rect x="3" y="4.5" width="18" height="15" rx="2.5"/><path d="M3 9h18"/><circle cx="6.2" cy="6.8" r=".6"/><circle cx="8.4" cy="6.8" r=".6"/>',
    "shield": '<path d="M12 3l8 3v6c0 5-3.6 8-8 9-4.4-1-8-4-8-9V6z"/><path d="M8.5 12l2.5 2.5 4.5-5"/>',
    "plug": '<path d="M9 3v5M15 3v5M6 8h12v3a6 6 0 0 1-12 0zM12 17v4"/>',
    "spark": '<path d="M12 3l2.2 6.3 6.3 2.2-6.3 2.2L12 20l-2.2-6.3L3.5 11.5l6.3-2.2z"/>',
    "wrench": '<path d="M14.5 5.5a4 4 0 0 0-5 5L4 16l4 4 5.5-5.5a4 4 0 0 0 5-5l-2.5 2.5-3-1-1-3z"/>',
    "lock": '<rect x="5" y="11" width="14" height="10" rx="2"/><path d="M8 11V8a4 4 0 0 1 8 0v3"/>',
    "db": '<ellipse cx="12" cy="6" rx="7" ry="3"/><path d="M5 6v12c0 1.7 3.1 3 7 3s7-1.3 7-3V6M5 12c0 1.7 3.1 3 7 3s7-1.3 7-3"/>',
    "check": '<path d="M5 12.5l4.5 4.5L19 7.5"/>',
    "bot": '<rect x="5" y="8" width="14" height="11" rx="2.5"/><path d="M12 4.5V8"/><circle cx="9.5" cy="13" r="1"/><circle cx="14.5" cy="13" r="1"/>',
    "mask": '<path d="M3 9c3-1.6 6-1.6 9 .4 3-2 6-2 9-.4 0 4.4-2.6 7-5 7-1.8 0-2.8-1.6-4-1.6s-2.2 1.6-4 1.6c-2.4 0-5-2.6-5-7z"/>',
    "graph": '<circle cx="6" cy="6" r="2.5"/><circle cx="18" cy="6" r="2.5"/><circle cx="12" cy="18" r="2.5"/><path d="M8.5 6h7M7.2 8.2l3.6 7.6M16.8 8.2l-3.6 7.6"/>',
    "gauge": '<path d="M4 20h16M4 20V4"/><path d="M7 16l4-5 3 3 5-7"/>',
    "file": '<path d="M7 3h8l4 4v14H7zM15 3v4h4M10 12h6M10 16h6"/>',
    "bench": '<rect x="4" y="4" width="16" height="16" rx="2"/><path d="M8 15v-3M12 15V9M16 15v-5"/>',
}

STYLE = """
:root{--bg:#f6f8fa;--panel:#ffffff;--grp:#eef2f6;--line:#c9d1d9;--ink:#1f2328;--muted:#59636e;--arrow:#57606a;
--code:#e7f5ec;--codeS:#2f855a;--model:#fdf0e3;--modelS:#c05621;--pub:#ddeeff;--pubS:#2563a8;}
@media (prefers-color-scheme:dark){:root{--bg:#0d1117;--panel:#161b22;--grp:#11161d;--line:#30363d;--ink:#e6edf3;
--muted:#9198a1;--arrow:#8b949e;--code:#11281b;--codeS:#3fb950;--model:#2d1a0b;--modelS:#f0883e;--pub:#0f2238;--pubS:#58a6ff;}}
text{font-family:-apple-system,BlinkMacSystemFont,"Segoe UI",Helvetica,Arial,sans-serif;fill:var(--ink)}
.bg{fill:var(--bg)} .grp{fill:var(--grp);stroke:var(--line);stroke-width:1}
.pub{stroke:var(--pubS);stroke-width:1.4} .priv{stroke:var(--line);stroke-dasharray:6 4;stroke-width:1.4}
.frame{fill:none;stroke:var(--line);stroke-width:1.2;stroke-dasharray:3 3}
.box{fill:var(--panel);stroke:var(--line);stroke-width:1.2}
.code{fill:var(--code);stroke:var(--codeS)} .model{fill:var(--model);stroke:var(--modelS)}
.chip{fill:var(--grp)} .code+.chip{fill:var(--panel)}
.ic{color:var(--ink)} .icc{color:var(--codeS)} .icm{color:var(--modelS)}
.t{font-size:13.5px;font-weight:600} .s{font-size:11.5px;fill:var(--muted)}
.gt{font-size:13px;font-weight:700} .gs{font-size:11.5px;fill:var(--muted)}
.lab{font-size:11px;fill:var(--muted)} .a{fill:none;stroke:var(--arrow);stroke-width:1.5}
.ah{fill:var(--arrow)} .pill{font-size:12px}
"""

o = []
A = o.append
A(f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" role="img" '
  'aria-label="Architecture: a browser reaches the public Go gateway, which checks every request and passes it '
  'privately to the Python API. The API runs a LangGraph workflow whose agent node calls Claude and whose tools '
  'node offers only the tools the verification tier allows; every bank tool checks the tier again in SQLite. '
  'Tests run the same graph with stand-in or live models and grade from the audit log; a tau-bench experiment '
  'adds the same checks to Sierra\'s retail agent.">')
A(f"<style>{STYLE}</style>")
A('<defs><marker id="ah" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="7" markerHeight="7" '
  'orient="auto-start-reverse"><path class="ah" d="M0 0L10 5L0 10z"/></marker>')
for k, v in ICONS.items():
    A(f'<symbol id="i-{k}" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.7" '
      f'stroke-linecap="round" stroke-linejoin="round">{v}</symbol>')
A("</defs>")
A(f'<rect class="bg" width="{W}" height="{H}" rx="18"/>')


def group(x, y, w, h, title, sub, cls=""):
    A(f'<rect class="grp {cls}" x="{x}" y="{y}" width="{w}" height="{h}" rx="14"/>')
    A(f'<text class="gt" x="{x+16}" y="{y+24}">{title}</text>')
    if sub:
        A(f'<text class="gs" x="{x+16}" y="{y+41}">{sub}</text>')


def box(x, y, w, h, title, sub, icon, kind=""):
    A(f'<rect class="box {kind}" x="{x}" y="{y}" width="{w}" height="{h}" rx="10"/>')
    A(f'<rect class="chip" x="{x+9}" y="{y+(h-32)/2}" width="32" height="32" rx="8"/>')
    ic = {"code": "icc", "model": "icm"}.get(kind, "ic")
    A(f'<use href="#i-{icon}" class="{ic}" x="{x+14}" y="{y+(h-22)/2}" width="22" height="22"/>')
    if sub:
        A(f'<text class="t" x="{x+50}" y="{y+h/2-3}">{title}</text><text class="s" x="{x+50}" y="{y+h/2+13}">{sub}</text>')
    else:
        A(f'<text class="t" x="{x+50}" y="{y+h/2+4.5}">{title}</text>')


def pill(x, y, w, text):
    A(f'<rect class="box code" x="{x}" y="{y}" width="{w}" height="32" rx="16"/>')
    A(f'<use href="#i-check" class="icc" x="{x+10}" y="{y+8}" width="16" height="16"/>')
    A(f'<text class="pill" x="{x+32}" y="{y+20.5}">{text}</text>')


def arrow(d, label=None, lx=0, ly=0, anchor="middle", both=False, dash=False):
    ms = ' marker-start="url(#ah)"' if both else ""
    ds = ' stroke-dasharray="5 4"' if dash else ""
    A(f'<path class="a" d="{d}"{ms} marker-end="url(#ah)"{ds}/>')
    if label:
        A(f'<text class="lab" x="{lx}" y="{ly}" text-anchor="{anchor}">{label}</text>')


# ---- runtime: four columns -------------------------------------------------------------
group(20, 40, 160, 440, "Visitor", "anyone with the link")
box(32, 100, 136, 52, "Browser", "/ and /break", "browser")
# legend
A('<text class="gs" x="36" y="346">Key</text>')
A('<rect class="box code" x="36" y="358" width="16" height="16" rx="4"/><text class="lab" x="60" y="370">decided by code</text>')
A('<rect class="box model" x="36" y="384" width="16" height="16" rx="4"/><text class="lab" x="60" y="396">decided by the model</text>')
A('<rect class="grp priv" x="36" y="410" width="16" height="16" rx="4"/><text class="lab" x="60" y="422">no public address</text>')
arrow("M36 438H52")
A('<text class="lab" x="60" y="442">message going in</text>')
arrow("M52 458H36")
A('<text class="lab" x="60" y="462">reply streamed back</text>')

group(205, 40, 215, 440, "Gateway app", "Fly.io · public · Go", "pub")
box(217, 100, 191, 52, "Go gateway", "the only way in", "shield")
for i, t in enumerate(["Session token (HMAC)", "20 msgs / 10 min per IP", "50 new chats a day",
                       "Messages up to 4 KB", "Serves the React page"]):
    pill(217, 172 + i * 44, 191, t)

group(445, 40, 565, 440, "Agent app", "Fly.io · private, reached only by the gateway · Python", "priv")
box(465, 100, 220, 52, "Python API", "sessions · streams events", "plug")
A('<rect class="frame" x="465" y="172" width="290" height="292" rx="12"/>')
A('<use href="#i-graph" class="ic" x="477" y="180" width="18" height="18"/><text class="gt" x="501" y="194">LangGraph workflow</text>')
box(480, 212, 260, 48, "Agent node", "Claude replies or picks tools", "bot", "model")
box(480, 286, 260, 48, "Tools node · check 1", "runs only tools the tier allows", "wrench", "code")
box(480, 360, 260, 48, "Handover node", "locked: fixed reply, no model", "lock", "code")
A('<text class="lab" x="480" y="440">State and memory: LangGraph checkpointer</text>')
box(775, 286, 220, 48, "Bank.call · check 2", "tier re-checked · 14 tools", "shield", "code")
box(775, 372, 220, 48, "SQLite", "customers, cards, audit log", "db")

group(1025, 40, 170, 440, "Anthropic", "outside Fly")
box(1035, 160, 152, 48, "Claude API", "claude-haiku-5-5", "spark", "model")

# runtime arrows
arrow("M168 117H213", "HTTPS", 187, 110)
arrow("M213 136H172")
arrow("M408 117H461")
arrow("M461 136H412")
arrow("M645 152V208", "message", 637, 166, "end")
arrow("M675 208V156", "reply", 683, 186, "start")
arrow("M740 236H760V184H1031", "messages + allowed tools", 895, 176, both=True)
A('<text class="lab" x="895" y="200" text-anchor="middle">reply or tool call</text>')
arrow("M590 260V282", "tool call", 582, 276, "end")
arrow("M640 286V264", "result", 648, 276, "start")
arrow("M740 310H771")
arrow("M885 334V368", "reads, writes, logs", 893, 356, "start")
arrow("M700 334V356", "locked", 708, 350, "start")

# ---- testing ---------------------------------------------------------------------------
group(20, 500, 1175, 250, "Testing", "runs on a laptop · not deployed")
box(40, 552, 240, 52, "Stand-in models", "obedient, persuaded, fuzzer", "bot")
box(40, 614, 240, 52, "Live Claude model", "scripted customers and attackers", "spark", "model")
box(320, 583, 240, 52, "Same LangGraph agent", "agent/graph.py, unchanged", "graph")
box(600, 583, 230, 52, "Graded from audit log", "no LLM judge · pass^k", "gauge")
box(870, 583, 305, 52, "Results", "results/*.json · docs/iteration-log.md", "file")
arrow("M280 578H298V601H316")
arrow("M280 640H298V617H316")
arrow("M560 609H596")
arrow("M830 609H866")
box(40, 682, 1135, 52, "τ-bench retail · tau2-bench-experiment/",
    "the same two checks added to Sierra's stock retail agent · 114 standard tasks and 9 uncooperative-user tasks · "
    "graded by the benchmark and by a tool-log check", "bench")

A("</svg>")
open(sys.argv[1], "w").write("\n".join(o) + "\n")
