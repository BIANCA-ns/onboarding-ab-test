"""Write the one-page summary as Markdown and, when Chrome is available, as PDF."""
import json
import shutil
import subprocess
import tempfile
from pathlib import Path

import mistune
import pandas as pd

import abtest as ab

r = pd.read_csv(ab.ROOT / "outputs/results.csv").set_index("metric")
s = pd.read_csv(ab.ROOT / "outputs/segments.csv").set_index(["metric", "platform"])
w = pd.read_csv(ab.ROOT / "outputs/weekly.csv")
f = json.loads((ab.ROOT / "outputs/facts.json").read_text())
a, c, t, x = r.loc["activated_7d"], r.loc["crashed_7d"], r.loc["tickets_7d"], r.loc["canceled_7d"]
and_, ios = s.loc[("crashed_7d", "android")], s.loc[("crashed_7d", "ios")]
P = lambda v: f"{v * 100:.1f}%"
D = lambda v: f"{v * 100:+.1f}".replace("-", "\u2212")
T = lambda v: f"{v:+.3f}".replace("-", "\u2212")
per_day = 4000 / f["days_enrolled"]
need = f["crash_users_needed"]

text = f"""# Fix the Android crashes, then launch the new welcome screen

**Cedarline Money | A/B test, Sep 14 to Oct 11, 2026 | 4,000 eligible new users** (fictional company, synthetic data)

**Decision: investigate before launch.** The new screen helps more people finish setup, but it may also crash more often. The test cannot rule out a crash increase above the agreed limit.

| Within 7 days of assignment | Control | New screen | Change (95% interval) | Limit | Result |
|---|---:|---:|---:|---:|---|
| **Setup completed** | {P(a.control)} | {P(a.new_screen)} | {D(a['diff'])} pts ({D(a.low)} to {D(a.high)}) | above 0 | Improved |
| Users with a crash | {P(c.control)} | {P(c.new_screen)} | {D(c['diff'])} pts ({D(c.low)} to {D(c.high)}) | +1.0 | **Not cleared** |
| Support tickets per user | {t.control:.3f} | {t.new_screen:.3f} | {T(t['diff'])} ({T(t.low)} to {T(t.high)}) | +0.030 | Pass |
| Accounts canceled | {P(x.control)} | {P(x.new_screen)} | {D(x['diff'])} pts ({D(x.low)} to {D(x.high)}) | +1.5 | Pass |

## Findings

- **The gain is unlikely to be chance, but its size is uncertain.** Completion rose by 12.5% in relative terms (p = {a.p_value:.3f}). For every 10,000 new users, that is about 500 more finishing setup, with a plausible range of {round(a.low * 1e4, -1):.0f} to {round(a.high * 1e4, -1):.0f}. The low end sits just under the 2-point gain we consider worth shipping.
- **The extra crashes are on Android.** There, users with a crash went from {P(and_.control)} to {P(and_.new_screen)}. On iPhone the rate stayed at {P(ios.control)}. This split was not planned, so treat it as a strong lead and not as proof.
- **The gain shrank over time.** It was {D(w['diff'][0])} points in week 1 and {D(w['diff'][3])} in week 4. The trend could be chance (p = {f['weekly_trend_p']:.2f}) or early novelty wearing off.
- **The test itself looks sound.** The split was even, the planned size and duration were reached, and the result holds under four other ways of counting users.

## Recommendation

1. **Hold the launch** and have engineering review the Android crash logs for the new screen.
2. **Rerun after the fix** with at least {need:,} eligible users per arm. At the current pace that takes about {2 * need / per_day:.0f} days. This size gives an 80% chance of clearing the crash limit if the fix removes the difference.
3. **If crashes clear the limit, launch and keep 10% of new users on the old screen** for eight weeks, to see whether the gain lasts.

## Limits

- The test was sized for setup completion and was too small to settle a crash limit of 1 point.
- The data does not include crash logs, device models or app versions, so the cause is unknown.
- Seven days says nothing about long-term retention or revenue.
- The plan, limits and side-effect figures are assumptions added to a practice brief.
"""
out = ab.ROOT / "reports"
(out / "executive_summary.md").write_text(text)
fonts = "".join(f"@font-face{{font-family:Figtree;font-weight:{w};src:url({(ab.ROOT / 'src/assets' / n).as_uri()})}}"
                for w, n in [(400, "Figtree-Regular.ttf"), (700, "Figtree-Bold.ttf")])
css = fonts + """@page{size:Letter;margin:.55in .65in}
body{font:10.2pt/1.4 Figtree,Arial,sans-serif;color:#23262d;margin:0;-webkit-print-color-adjust:exact}
h1{font-size:21pt;line-height:1.12;letter-spacing:-.02em;margin:0 0 5pt}h2{font-size:12.5pt;margin:10pt 0 3pt}p{margin:0 0 6pt}
ul,ol{margin:0;padding-left:15pt}li{margin:0 0 2.5pt}
.cards{display:grid;grid-template-columns:1fr 1fr;gap:10pt;margin:8pt 0}
.card{border-radius:14pt;padding:11pt 15pt;background:#4338ca;color:#fff}.card.risk{background:#f7b32b;color:#23262d}
.card b{display:block;font-size:30pt;line-height:1;letter-spacing:-.04em}.card span{font-size:9.6pt}
table{border-collapse:collapse;width:100%;margin:6pt 0;font-size:9.4pt}
th{color:#5d616b;font-weight:400;text-align:left}th,td{padding:4pt 9pt 4pt 0;border-bottom:.7pt solid #d3d4da}"""
cards = f"""<div class="cards"><div class="card"><b>{D(a['diff'])}</b>points more people finish setup<br><span>Could be {D(a.low)} to {D(a.high)}</span></div>
<div class="card risk"><b>{D(c['diff'])}</b>points more people with a crash<br><span>Could be {D(c.low)} to {D(c.high)}. Limit +1.0</span></div></div>"""
chrome = next((p for p in map(shutil.which, ["google-chrome", "chromium", "chrome"]) if p), None)
if chrome:
    body = mistune.create_markdown(plugins=["table"])(text).replace("<table>", cards + "<table>", 1)
    with tempfile.TemporaryDirectory() as d:
        page = Path(d) / "s.html"
        page.write_text(f"<!DOCTYPE html><meta charset=utf-8><title>Welcome screen A/B test</title><style>{css}</style>{body}")
        subprocess.run([chrome, "--headless", "--no-sandbox", "--disable-gpu", "--no-pdf-header-footer",
                        f"--print-to-pdf={out / 'executive_summary.pdf'}", page.as_uri()], check=True, capture_output=True, timeout=60)
else:
    print("Chrome not found: Markdown summary written, PDF skipped")
