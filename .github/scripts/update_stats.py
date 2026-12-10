"""Atualiza os números de contribuição dentro de assets/profile.svg."""
import datetime as dt
import json
import os
import re
import urllib.request

USER = os.environ.get("GH_USER", "assiskn")
SVG = "assets/profile.svg"


def query(q):
    req = urllib.request.Request(
        "https://api.github.com/graphql",
        data=json.dumps({"query": q}).encode(),
        headers={"Authorization": f"bearer {os.environ['GH_TOKEN']}"},
    )
    with urllib.request.urlopen(req, timeout=30) as res:
        body = json.load(res)
    if body.get("errors"):
        raise SystemExit(body["errors"])
    return body["data"]["user"]


years = query(f'{{user(login:"{USER}"){{contributionsCollection{{contributionYears}}}}}}')
today = dt.datetime.now(dt.timezone.utc).date()
total, weeks = 0, {}

for year in years["contributionsCollection"]["contributionYears"]:
    cal = query(
        f'{{user(login:"{USER}"){{contributionsCollection('
        f'from:"{year}-01-01T00:00:00Z",to:"{year}-12-31T23:59:59Z")'
        "{contributionCalendar{totalContributions weeks{contributionDays{date contributionCount}}}}}}"
    )["contributionsCollection"]["contributionCalendar"]
    total += cal["totalContributions"]
    for week in cal["weeks"]:
        for day in week["contributionDays"]:
            date = dt.date.fromisoformat(day["date"])
            if date <= today:
                sunday = date - dt.timedelta((date.weekday() + 1) % 7)
                weeks[sunday] = weeks.get(sunday, 0) + day["contributionCount"]

keys = sorted(weeks)
best = run = 0
for key in keys:
    run = run + 1 if weeks[key] else 0
    best = max(best, run)

if keys and not weeks[keys[-1]]:
    keys.pop()  # a semana atual ainda está em aberto
streak = 0
for key in reversed(keys):
    if not weeks[key]:
        break
    streak += 1


def plural(n):
    return f"{n} week" if n == 1 else f"{n} weeks"


with open(SVG, encoding="utf-8") as f:
    svg = f.read()

for label, value in (
    ("total contributions", str(total)),
    ("week streak", plural(streak)),
    ("longest week streak", plural(best)),
):
    pattern = rf"(>{label} *</tspan><tspan[^>]*>)[^<]*"
    svg, found = re.subn(pattern, rf"\g<1>{value}", svg)
    if found != 1:
        raise SystemExit(f"campo '{label}' não encontrado no SVG")

svg = re.sub(r"\d+ contributions\. See you", f"{total} contributions. See you", svg)

with open(SVG, "w", encoding="utf-8") as f:
    f.write(svg)
print(total, streak, best)
