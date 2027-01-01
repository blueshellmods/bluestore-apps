# builds web.json for the website from the same lists the Wii U app uses
import json, os, re, urllib.request

def fetch(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BlueStore-site"})
    try:
        return json.load(urllib.request.urlopen(req, timeout=60))
    except Exception as e:
        print("::warning::Could not load", url, e)
        return None

hpp = open("app/gui/HiddenApps.hpp").read()
def names(var):
    block = re.search(var + r"\[\] = \{(.*?)\};", hpp, re.S).group(1)
    return {n.lower() for n in re.findall(r'"([^"]*)"', block)}
titles, cats = names("HIDDEN_TITLES"), names("HIDDEN_CATEGORIES")

apps, seen = [], set()
def add(id, title, author, category, version, description, details, icon, zip, console="Wii U"):
    if (console, id.lower()) in seen or title.lower() in titles or category in cats:
        return
    seen.add((console, id.lower()))
    apps.append(dict(id=id, title=title, author=author, category=category, version=version,
        description=description, details=details, icon=icon, zip=zip, console=console))

for base, data in (("", json.load(open("site/repo.json"))),
                   ("https://wiiu.cdn.fortheusers.org/", fetch("https://wiiu.cdn.fortheusers.org/repo.json"))):
    for p in (data or {}).get("packages", []):
        n = p["name"]
        add(n, p.get("title", n), p.get("author", ""), p.get("category", ""), p.get("version", ""),
            p.get("description", ""), p.get("details", "").replace("\\n", "\n"),
            f"{base}packages/{n}/icon.png", f"{base}zips/{n}.zip")

osc = "https://hbb1.oscwii.org/api/"
for a in fetch(osc + "v4/contents") or fetch(osc + "v3/contents") or []:
    if "vwii" not in a.get("supported_platforms", []) or "writes_to_nand" in a.get("flags", []):
        continue
    assets, d = a.get("assets", {}), a.get("description", {})
    icon, zip = assets.get("icon", {}).get("url"), assets.get("archive", {}).get("url")
    if zip:
        add(a["slug"], a.get("name", a["slug"]), a.get("author", ""), a.get("category", ""), a.get("version", ""),
            d.get("short", ""), d.get("long", ""), icon or "res/default.png", zip, "vWii")

if os.path.exists("site/modlinks.json"):
    apps.extend(json.load(open("site/modlinks.json")))
json.dump(apps, open("site/web.json", "w"))

# the front page list is the same file the app is built from
try:
    front = open("app/gui/FrontPage.hpp").read()
    block = re.search(r"FRONT_PAGE\[\] = \{(.*?)\};", front, re.S).group(1)
    json.dump(re.findall(r'"([^"]*)"', block), open("site/front.json", "w"))
except (OSError, AttributeError):
    print("::warning::No front page list found, showing Pac-Man Duels")
print(len(apps), "apps on the website")
