# Turns the GameBanana mods in mods.json into BlueStore packages.
# The app picks the region folder, so each mod is stored once.
import json, os, shutil, subprocess, urllib.request, zipfile

GAMES = {"nsmbu": "New Super Mario Bros. U", "mk8": "Mario Kart 8",
         "splatoon": "Splatoon", "sm3dw": "Super Mario 3D World"}
BUDGET = 450 * 1024 * 1024  # room for mods under the 1 GB Pages limit

def download(url, path):
    req = urllib.request.Request(url, headers={"User-Agent": "BlueStore-site"})
    with urllib.request.urlopen(req, timeout=300) as r, open(path, "wb") as f:
        shutil.copyfileobj(r, f)

def find_root(folder):
    """The one folder that holds content/ or aoc/, or None if unclear."""
    roots = set()
    for here, dirs, _ in os.walk(folder):
        if {d.lower() for d in dirs} & {"content", "aoc"}:
            roots.add(here)
            dirs[:] = []
    return roots.pop() if len(roots) == 1 else None

os.makedirs("site/mods", exist_ok=True)
catalogue, links, used = [], [], 0
for mod in json.load(open("mods.json")):
    gb, title = mod["gb"], str(mod["gb"])
    try:
        download(f"https://gamebanana.com/apiv11/Mod/{gb}/ProfilePage", "mod.json")
        info = json.load(open("mod.json"))
        title, game = info["_sName"], GAMES[mod["game"]]
        author = info.get("_aSubmitter", {}).get("_sName", "GameBanana")
        images = info.get("_aPreviewMedia", {}).get("_aImages", [])
        icon = f'{images[0]["_sBaseUrl"]}/{images[0]["_sFile"]}' if images else ""
        links.append(dict(id=f"mod{gb}", title=title, author=author, category="mod", version="",
            description=f"{game} mod", details=f"By {author}. One-tap install is in the BlueStore app.",
            icon=icon or "res/default.png", zip=f"https://gamebanana.com/mods/{gb}", console="Wii U"))

        files = [f for f in info.get("_aFiles", []) if "cemu" not in f["_sFile"].lower() or "wiiu" in f["_sFile"].lower()]
        newest = max(files, key=lambda f: f.get("_tsDateAdded", 0))
        if used + newest["_nFilesize"] > BUDGET:
            raise ValueError("too big to host")
        shutil.rmtree("unpacked", ignore_errors=True)
        os.makedirs("unpacked")
        download(newest["_sDownloadUrl"], "mod.archive")
        subprocess.check_call(["bsdtar", "-xf", "mod.archive", "-C", "unpacked"])
        root = find_root("unpacked")
        if not root:
            raise ValueError("folder layout needs checking by hand")
        zip_path = f"site/mods/mod{gb}.zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            for here, _, names in os.walk(root):
                for n in names:
                    source = os.path.join(here, n)
                    inside = os.path.relpath(source, root).replace(os.sep, "/")
                    top, _, rest = inside.partition("/")
                    if top.lower() in ("content", "aoc") and rest:
                        z.write(source, f"{top.lower()}/{rest}")
        if used + os.path.getsize(zip_path) > BUDGET:
            os.remove(zip_path)
            raise ValueError("too big to host")
        used += os.path.getsize(zip_path)
        catalogue.append(dict(id=f"mod{gb}", title=title, author=author, game=mod["game"],
            zip=f"mods/mod{gb}.zip", icon=icon))
    except Exception as e:
        print(f"::warning::Mod {gb} ({title}) is not in the app: {e}")

json.dump(catalogue, open("site/modcat.json", "w"))
json.dump(links, open("site/modlinks.json", "w"))
print(f"{len(catalogue)} mods in the app, {used // 1048576} MB")
