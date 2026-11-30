#!/usr/bin/env python3
"""Flux iCal météo Sarran V1.0 (29/11/2026). MET Norway -> METEO_SARRAN.ics (événements « journée entière », ~9 jours).
UID stables : un abonnement met à jour les jours déjà créés."""
import json, urllib.request, datetime as dt, os
from zoneinfo import ZoneInfo
LAT, LON, TZ = 45.40, 1.94, ZoneInfo("Europe/Paris")
d = json.load(urllib.request.urlopen(urllib.request.Request(
    f"https://api.met.no/weatherapi/locationforecast/2.0/complete?lat={LAT}&lon={LON}",
    headers={"User-Agent": "meteo-chantier-sarran/1.0"}), timeout=25))
days = {}
for t in d["properties"]["timeseries"]:
    ts = dt.datetime.fromisoformat(t["time"].replace("Z", "+00:00")).astimezone(TZ)
    i = t["data"]["instant"]["details"]
    x = days.setdefault(ts.date(), dict(tmin=99, tmax=-99, rain=0.0, gust=0.0, sym=[]))
    x["tmin"] = min(x["tmin"], i.get("air_temperature", 99)); x["tmax"] = max(x["tmax"], i.get("air_temperature", -99))
    if 7 <= ts.hour <= 18:
        x["gust"] = max(x["gust"], i.get("wind_speed_of_gust", i.get("wind_speed", 0)) * 3.6)
        n = t["data"].get("next_1_hours")
        if n: x["rain"] += n["details"].get("precipitation_amount", 0)
        s = t["data"].get("next_6_hours", {}).get("summary", {}).get("symbol_code", "")
        if s and ts.hour in (9, 15): x["sym"].append(s)
def icone(x):
    s = " ".join(x["sym"])
    if "thunder" in s: return "⛈️"
    if "snow" in s or "sleet" in s: return "🌨️"
    if x["rain"] >= 5: return "🌧️"
    if x["rain"] > 0: return "🌦️"
    return "☀️" if "clearsky" in s or "fair" in s else "☁️"
now = dt.datetime.now(dt.timezone.utc).strftime("%Y%m%dT%H%M%SZ")
L = ["BEGIN:VCALENDAR", "VERSION:2.0", "PRODID:-//Sarran meteo//FR", "CALSCALE:GREGORIAN",
     "X-WR-CALNAME:Météo Sarran", "X-WR-TIMEZONE:Europe/Paris", "REFRESH-INTERVAL;VALUE=DURATION:PT6H", "X-PUBLISHED-TTL:PT6H"]
for day in sorted(days):
    x = days[day]
    if day < dt.datetime.now(TZ).date() or day > dt.datetime.now(TZ).date() + dt.timedelta(days=8): continue
    alerte = x["rain"] >= 2 or x["gust"] > 35   # seuils : pluie >= 2 mm (7-19 h) ou rafales > 35 km/h
    summ = f"{'⚠️ ' if alerte else ''}{icone(x)} {x['tmin']:.0f}/{x['tmax']:.0f}°C · {x['rain']:.1f} mm · raf. {x['gust']:.0f} km/h"
    L += ["BEGIN:VEVENT", f"UID:meteo-sarran-{day:%Y%m%d}@sarran", f"DTSTAMP:{now}",
          f"DTSTART;VALUE=DATE:{day:%Y%m%d}", f"DTEND;VALUE=DATE:{day + dt.timedelta(days=1):%Y%m%d}",
          f"SUMMARY:{summ}", "DESCRIPTION:Sarran (19800) · pluie et rafales 7 h-19 h · source MET Norway",
          "TRANSP:TRANSPARENT"]
    if alerte:  # alerte la veille à 21 h (événement journée entière = minuit, -3 h)
        L += ["BEGIN:VALARM", "ACTION:DISPLAY", f"DESCRIPTION:{summ}", "TRIGGER:-PT3H", "END:VALARM"]
    L.append("END:VEVENT")
L.append("END:VCALENDAR")
out = os.path.join(os.path.dirname(os.path.abspath(__file__)), "METEO_SARRAN.ics")
open(out, "w", encoding="utf-8", newline="").write("\r\n".join(L) + "\r\n"); print(out, len(L))
