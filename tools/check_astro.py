# -*- coding: utf-8 -*-
"""JPL Horizons の値と比べ、天体位置の誤差を表示する（ネット接続が要る）。"""
import re
import urllib.parse
import urllib.request
from datetime import datetime, timedelta, timezone
from astro import positions

IDS = {"月": 301, "太陽": 10, "水星": 199, "金星": 299, "火星": 499, "木星": 599, "土星": 699}
START = datetime(2026, 12, 20, 3, tzinfo=timezone.utc)
for name, code in IDS.items():
    q = {"format": "text", "COMMAND": f"'{code}'", "OBJ_DATA": "NO", "MAKE_EPHEM": "YES", "EPHEM_TYPE": "OBSERVER",
         "CENTER": "'500@399'", "START_TIME": "'2026-12-20 03:00'", "STOP_TIME": "'2027-12-20 03:00'",
         "STEP_SIZE": "'5 d'", "QUANTITIES": "'31'", "CSV_FORMAT": "YES"}
    url = "https://ssd.jpl.nasa.gov/api/horizons.api?" + urllib.parse.urlencode(q)
    text = urllib.request.urlopen(url, timeout=60).read().decode()
    rows = text.split("$$SOE")[1].split("$$EOE")[0].strip().splitlines()
    errs = []
    for n, row in enumerate(rows):
        ref = float(re.findall(r"-?\d+\.\d+", row.split(",", 1)[1])[0])
        mine = positions(START + timedelta(days=5 * n))[name]
        errs.append(abs((mine - ref + 180) % 360 - 180))
    print(f"{name}: {len(errs)}日分 最大誤差 {max(errs):.3f}度")
