"""What is it like at the Taj right now? Time of day from the real sun, moon from the real moon, festivals from both."""
import math, json, os
from datetime import datetime, date, timedelta, timezone
IST = timezone(timedelta(hours=5, minutes=30)); LAT, LON = 27.175, 78.042
J2000 = datetime(2000, 1, 1, 12, tzinfo=timezone.utc); SYN = 29.530588861

def lunation(k):
    """Moment of new moon k (k + .5 is a full moon), after Meeus. Good to a few minutes."""
    T = k / 1236.85; r = math.radians
    jde = 2451550.09766 + SYN * k + .00015437 * T * T; E = 1 - .002516 * T
    M, m, f = r(2.5534 + 29.1053567 * k), r(201.5643 + 385.81693528 * k), r(160.7108 + 390.67050284 * k); s = math.sin; full = k % 1 > .25
    a = (-.40614, .17302, .01614, .01043, .00734, -.00515, .00209) if full else (-.4072, .17241, .01608, .01039, .00739, -.00514, .00208)
    jde += a[0] * s(m) + a[1] * E * s(M) + a[2] * s(2 * m) + a[3] * s(2 * f) + a[4] * E * s(m - M) + a[5] * E * s(m + M) + a[6] * E * E * s(2 * M) - .00111 * s(m - 2 * f) - .00057 * s(m + 2 * f)
    return J2000 + timedelta(days=jde - 2451545.0 - 70 / 86400)

def near(d): return round((datetime(d.year, d.month, d.day, tzinfo=IST) - J2000).days / SYN)
def moon_age(t):
    """0..1 through the cycle: 0 new, .5 full."""
    k = near(t) + 1
    while lunation(k) > t: k -= 1
    a, f, b = lunation(k), lunation(k + .5), lunation(k + 1)
    return .5 * (t - a) / (f - a) if t < f else .5 + .5 * (t - f) / (b - f)

def hijri_month(k):
    """First day of the lunar month after new moon k: the crescent is seen in India once it is about 22 h old at dusk."""
    n = lunation(k).astimezone(IST); eve = datetime(n.year, n.month, n.day, 18, 30, tzinfo=IST)
    while eve - n < timedelta(hours=22): eve += timedelta(days=1)
    return eve.date() + timedelta(days=1)
RAM0 = near(date(2026, 2, 17))          # Ramadan 1447; it comes round every 12 lunations
FIX = json.load(open(os.path.join(os.path.dirname(__file__), "sightings.json"))) if os.path.exists(os.path.join(os.path.dirname(__file__), "sightings.json")) else {}
def ramadan(d):
    """(first fast, eid) of the Ramadan nearest to d. sightings.json overrides the forecast, e.g. {"2027": ["2027-02-09", "2027-03-11"]}"""
    k = RAM0 + 12 * round((near(d) - RAM0) / 12); a, b = hijri_month(k), hijri_month(k + 1)
    if str(a) in FIX or str(a.year) in FIX: a, b = map(date.fromisoformat, FIX.get(str(a), FIX.get(str(a.year))))
    return a, b
def bakrid(d):
    k = RAM0 + 3 + 12 * round((near(d) - RAM0 - 3) / 12); return hijri_month(k) + timedelta(days=9)
def diwali(y):
    k = near(date(y, 10, 1)) - 1
    while lunation(k) < datetime(y, 10, 17, 12, tzinfo=timezone.utc): k += 1
    n = lunation(k).astimezone(IST); return n.date() - timedelta(days=(n.hour, n.minute) < (18, 30))
def holi(y):
    k = near(date(y, 2, 1)) - 1.5
    while lunation(k) < datetime(y, 2, 27, tzinfo=IST): k += 1
    n = lunation(k).astimezone(IST); return n.date() + timedelta(days=n.hour >= 17)

def sun(d):
    """Sunrise and sunset at Agra, IST."""
    n = d.timetuple().tm_yday; g = math.tau / 365 * (n - 1)
    eq = 229.18 * (.000075 + .001868 * math.cos(g) - .032077 * math.sin(g) - .014615 * math.cos(2 * g) - .040849 * math.sin(2 * g))
    dec = .006918 - .399912 * math.cos(g) + .070257 * math.sin(g) - .006758 * math.cos(2 * g) + .000907 * math.sin(2 * g)
    la = math.radians(LAT); h = math.degrees(math.acos(math.cos(math.radians(90.833)) / (math.cos(la) * math.cos(dec)) - math.tan(la) * math.tan(dec)))
    at = lambda m: datetime(d.year, d.month, d.day, tzinfo=timezone.utc) + timedelta(minutes=m)
    return at(720 - 4 * (LON + h) - eq).astimezone(IST), at(720 - 4 * (LON - h) - eq).astimezone(IST)

SEASON = dict(zip(range(1, 13), "winter winter spring spring summer summer monsoon monsoon monsoon autumn autumn winter".split()))
def now(t):
    t = t.astimezone(IST); d = t.date(); up, down = sun(d); m = lambda x: timedelta(minutes=x)
    if up - m(35) <= t < up.replace(hour=11, minute=0): time = "morning"
    elif up <= t < down - m(75): time = "afternoon"
    elif up <= t < down + m(45): time = "evening"
    else: time = "night"
    eve = d if t.hour >= 12 else d - timedelta(days=1)       # a night belongs to the evening it began on
    dark = time in ("evening", "night"); on = eve if time == "night" else d
    s = dict(season=SEASON[on.month], time=time, fest=None, moon=round(moon_age(datetime(eve.year, eve.month, eve.day, 21, tzinfo=IST) if time == "night" else datetime(d.year, d.month, d.day, 18, tzinfo=IST)), 3))
    a, e = ramadan(d); b = bakrid(d); md = (on.month, on.day)
    if (dark and md == (12, 31)) or md == (1, 1): s["fest"] = "newyear"
    elif (12, 18) <= md <= (12, 30): s["fest"] = "christmas"
    elif dark and abs((on - diwali(on.year)).days) <= 1: s["fest"] = "diwali"
    elif not dark and 0 <= (on - holi(on.year)).days <= 1: s["fest"] = "holi"
    elif not dark and md in ((1, 14), (1, 26), (8, 15)): s["fest"] = "kites"
    elif e <= on <= e + timedelta(days=1) or b <= on <= b + timedelta(days=1): s["fest"] = "eid"
    elif a <= d < e and not (time == "night" and eve == e - timedelta(days=1)) or (a <= eve < e and time == "night"):
        s["fest"] = "ramadan"; s["of"] = (e - a).days
        s["fasts"] = (d - a).days + (t >= down) if d >= a else 0   # one lantern is lit at each iftar
        if time == "night" and d < e and up - m(125) <= t < up: s["time"] = "sehri"
    return s
def name(s): return "-".join(str(v) for v in (s["season"], s["time"], s["fest"], s.get("fasts"), s["moon"] if s["time"] in ("night", "sehri") or s["fest"] == "ramadan" else None) if v is not None)
if __name__ == "__main__": print(name(now(datetime.now(IST))))
