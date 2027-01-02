# Builds modgames.json: each Wii U game's GameBanana id, icon and title IDs.
# If a game is reported as not found, add "Name": <GameBanana id> to KNOWN.
import html, json, re, urllib.parse, urllib.request

KNOWN = {"New Super Mario Bros. U": 6391, "Mario Kart 8": 5709, "Splatoon": 6170, "Super Mario 3D World": 5872}
NAMES = list(KNOWN) + ["Super Smash Bros. for Wii U", "Super Mario Maker",
    "The Legend of Zelda: Breath of the Wild", "The Legend of Zelda: The Wind Waker HD",
    "The Legend of Zelda: Twilight Princess HD", "Pikmin 3", "Yoshi's Woolly World",
    "Donkey Kong Country: Tropical Freeze", "Captain Toad: Treasure Tracker", "Mario Party 10",
    "Hyrule Warriors", "Xenoblade Chronicles X", "Bayonetta 2", "Pokken Tournament",
    "Kirby and the Rainbow Curse", "Nintendo Land", "Star Fox Zero", "Paper Mario: Color Splash",
    "Mario Tennis: Ultra Smash", "Sonic Lost World", "Minecraft: Wii U Edition"]

def get(url):
    req = urllib.request.Request(url, headers={"User-Agent": "BlueStore-site"})
    return urllib.request.urlopen(req, timeout=60).read().decode("utf-8", "replace")

def banner(info):
    """The wide picture GameBanana shows in its game lists."""
    media = info.get("_aPreviewMedia") or {}
    url = ""
    for image in media.get("_aImages", []) if isinstance(media, dict) else []:
        if image.get("_sType") == "banner":
            url = image.get("_sUrl") or f'{image.get("_sBaseUrl", "")}/{image.get("_sFile", "")}'
    url = url or str(info.get("_sBannerUrl", ""))
    return url if url.startswith("http") and not url.endswith("/_.gif") else ""

def plain(name):
    return re.sub(r"[^a-z0-9]", "", name.lower().replace("é", "e"))

def picture(info):
    """A game's image address, whichever way GameBanana sends it."""
    for key in ("_sIconUrl", "_sBannerUrl", "_sPreviewUrl"):
        if str(info.get(key, "")).startswith("http"):
            return info[key]
    media = info.get("_aPreviewMedia") or {}
    for image in media.get("_aImages", []) if isinstance(media, dict) else []:
        url = image.get("_sUrl") or image.get("_sFile", "")
        if image.get("_sBaseUrl"):
            url = f'{image["_sBaseUrl"]}/{image.get("_sFile", "")}'
        if url.startswith("http"):
            return url
    return ""

# names GameBanana uses that differ from the console's
ALIAS = {"Super Smash Bros. for Wii U": "Super Smash Bros."}

# title IDs from a copy of the WiiUBrew title database
titles = {}
try:
    page = get("https://brecert.gitlab.io/_/Title_database_-_WiiUBrew.html")
    for row in re.split(r"<tr", page):
        cells = [html.unescape(re.sub(r"<[^>]+>", "", c)).strip() for c in re.findall(r"<td[^>]*>(.*?)</td>", row, re.S)]
        if len(cells) > 2 and re.fullmatch(r"00050000-[0-9A-Fa-f]{8}", cells[0]):
            region = next((c for c in cells[2:] if c in ("USA", "EUR", "JPN")), None)
            if region:
                titles.setdefault((plain(cells[1]), region), cells[0].replace("-", "").upper())
except Exception as e:
    print("::warning::No title database:", e)

# built in, so these four work even if the database can't be read
FIXED = {"New Super Mario Bros. U": ["0005000010101D00", "0005000010101E00", "0005000010101C00"],
    "Mario Kart 8": ["000500001010EC00", "000500001010ED00", "000500001010EB00"],
    "Splatoon": ["0005000010176900", "0005000010176A00", "0005000010162B00"],
    "Super Mario 3D World": ["0005000010145C00", "0005000010145D00", "0005000010106100"]}

games = []
for name in NAMES:
    try:
        banana = KNOWN.get(name)
        if not banana:
            found = json.loads(get("https://gamebanana.com/apiv11/Util/Game/NameMatch?_sName=" + urllib.parse.quote(ALIAS.get(name, name))))["_aRecords"]
            search = ALIAS.get(name, name)
            wanted = [plain(search + " (Wii U)"), plain(search)]
            match = sorted((r for r in found if plain(r["_sName"]) in wanted), key=lambda r: wanted.index(plain(r["_sName"])))
            if not match:
                print(f"::warning::{name} not found. Closest: {[(r['_sName'], r['_idRow']) for r in found[:4]]}")
                continue
            banana = match[0]["_idRow"]
        info = json.loads(get(f"https://gamebanana.com/apiv11/Game/{banana}/ProfilePage"))
        icon = picture(info)
        wide = banner(info)
        if not icon:
            print(f"::warning::{name}: no picture, fields were {list(info)}")
    except Exception as e:
        print(f"::warning::{name}: {e}")
        if name not in KNOWN:
            continue
        banana, icon, wide = KNOWN[name], "", ""
    ids = FIXED.get(name) or [titles.get((plain(name), r), "") for r in ("USA", "EUR", "JPN")]
    if not any(ids):
        print(f"::warning::{name}: no title ID, so browsing works but installing won't")
    games.append(dict(name=name, banana=banana, icon=icon, banner=wide, ids=ids))

json.dump(games, open("site/modgames.json", "w"))
print(len(games), "games in the Mods tab")
