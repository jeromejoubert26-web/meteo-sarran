#!/usr/bin/env python3
"""Alerte intempéries anormales Sarran V1.0 : lit MET Norway (4 jours), imprime les jours anormaux NON ENCORE signalés
(mémoire : alertes_signalees.txt). Seuils : rafales >= 60 km/h, pluie >= 20 mm/24 h, orage, neige, T min <= -8 °C."""
import json, urllib.request, datetime as dt, os
from zoneinfo import ZoneInfo
TZ = ZoneInfo("Europe/Paris")
S = dict(raf=60, pluie=20, tmin=-8)
d = json.load(urllib.request.urlopen(urllib.request.Request("https://api.met.no/weatherapi/locationforecast/2.0/complete?lat=45.40&lon=1.94", headers={"User-Agent": "meteo-chantier-sarran/1.0"}), timeout=25))
days = {}; today = dt.datetime.now(TZ).date()
for t in d["properties"]["timeseries"]:
    ts = dt.datetime.fromisoformat(t["time"].replace("Z", "+00:00")).astimezone(TZ)
    if not today <= ts.date() <= today + dt.timedelta(days=2): continue
    i = t["data"]["instant"]["details"]; x = days.setdefault(ts.date(), dict(raf=0, pluie=0, tmin=99, orage=False, neige=False))
    x["raf"] = max(x["raf"], i.get("wind_speed_of_gust", i.get("wind_speed", 0)) * 3.6); x["tmin"] = min(x["tmin"], i.get("air_temperature", 99))
    n = t["data"].get("next_1_hours")
    if n: x["pluie"] += n["details"].get("precipitation_amount", 0)
    for k in ("next_1_hours", "next_6_hours"):
        s = t["data"].get(k, {}).get("summary", {}).get("symbol_code", "")
        x["orage"] |= "thunder" in s; x["neige"] |= ("snow" in s or "sleet" in s)
vus = set(); new = []
for day, x in sorted(days.items()):
    m = []
    if x["raf"] >= S["raf"]: m.append(f"rafales {x['raf']:.0f} km/h")
    if x["pluie"] >= S["pluie"]: m.append(f"pluie {x['pluie']:.0f} mm")
    if x["orage"]: m.append("orage")
    if x["neige"]: m.append("neige")
    if x["tmin"] <= S["tmin"]: m.append(f"gel {x['tmin']:.0f} °C")
    key = f"{day}:{'|'.join(k.split()[0] for k in m)}"
    if m and key not in vus: new.append(f"{day:%a %d/%m} : {', '.join(m)}"); vus.add(key)
print("\n".join(new) if new else "RAS")
