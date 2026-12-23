"""Generate the standalone GitHub Pages demo from the real app's frontend."""
from pathlib import Path
import json
from energy import DEFAULT_SETTINGS, DEMO_DEVICES
ROOT=Path(__file__).parent
static=ROOT/"static"
html=(static/"index.html").read_text()
css=(static/"style.css").read_text()
js=(static/"app.js").read_text()
adapter=(static/"demo-adapter.js").read_text()
config="window.ENERGYLAB_CONFIG="+json.dumps({"settings":DEFAULT_SETTINGS,"devices":DEMO_DEVICES})+";"
html=html.replace('<link rel="icon" href="/favicon.svg">','').replace('<link rel="stylesheet" href="/style.css">',f"<style>{css}</style>")
html=html.replace('<script src="/app.js" defer></script>','')
html=html.replace('ENERGY INTELLIGENCE / 01','BROWSER DEMO / SAMPLE DATA').replace('Local workspace','Browser demo').replace('Data stays on this device','Data stays in this browser')
html=html.replace('EnergyLab · Independent portfolio project · Python + SQLite','EnergyLab · Browser-only preview · See GitHub for the Python/SQLite application')
html=html.replace('</body>',f'<script>{config}\n{adapter}\n{js}</script></body>')
(ROOT/"docs").mkdir(exist_ok=True)
(ROOT/"docs/index.html").write_text(html,encoding="utf-8")
