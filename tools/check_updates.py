import json, os, re, urllib.request

def latest(repo):
    req = urllib.request.Request(f"https://api.github.com/repos/{repo}/releases/latest")
    if os.environ.get("GH_TOKEN"):
        req.add_header("Authorization", "Bearer " + os.environ["GH_TOKEN"])
    return json.load(urllib.request.urlopen(req, timeout=30))

# same file name with the numbers ignored, so v1.2 matches v1.3
shape = lambda name: re.sub(r"\d+", "0", name.lower())

games = json.load(open("games.json", encoding="utf-8"))
updated, manual = [], []
for game in games:
    m = re.match(r"https://github\.com/([^/]+/[^/]+)/releases/download/([^/]+)/([^/?]+)$", game["download"])
    if not m:
        manual.append(f"{game['title']}: not a GitHub release link, check by hand")
        continue
    repo, tag, file = m.groups()
    try:
        release = latest(repo)
    except Exception as e:
        manual.append(f"{game['title']}: could not check ({e})")
        continue
    new = release["tag_name"]
    if urllib.request.unquote(tag) == new:
        continue
    version = re.sub(r"^[^\d]*", "", new) or new
    page = release["html_url"]
    assets = [a for a in release["assets"] if shape(a["name"]) == shape(urllib.request.unquote(file))]
    if len(assets) != 1 or game.get("unrar"):
        manual.append(f"{game['title']} {version} is out, update it by hand: {page}")
        continue
    updated.append(f"{game['title']}: {game['version']} -> {version} ({page})")
    game["version"] = version
    game["download"] = assets[0]["browser_download_url"]

if updated:
    with open("games.json", "w", encoding="utf-8") as f:
        json.dump(games, f, indent=2, ensure_ascii=False)
        f.write("\n")
for title, lines in (("Updated", updated), ("Needs a look", manual)):
    print(title, *lines, sep="\n  ")
with open("report.md", "w", encoding="utf-8") as f:
    if updated or any(" is out" in line for line in manual):
        f.write("@blueshellmods\n\n" + "\n".join("- " + x for x in updated + manual) + "\n")
