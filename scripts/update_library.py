"""Add newly published YouTube videos to library.json.

Reads each playlist's public RSS feed (public videos only, no API key)
and adds any video that is not yet in library.json. Existing entries are
kept; the Video Library page itself hides videos that stop being public.
"""
import json
import sys
import urllib.request
import xml.etree.ElementTree as ET

NS = {"a": "http://www.w3.org/2005/Atom", "yt": "http://www.youtube.com/xml/schemas/2015"}
FEED = "https://www.youtube.com/feeds/videos.xml?playlist_id="


def fetch(playlist_id):
    req = urllib.request.Request(FEED + playlist_id, headers={"User-Agent": "Mozilla/5.0"})
    with urllib.request.urlopen(req, timeout=30) as r:
        return r.read()


def merge(playlist, xml_bytes):
    root = ET.fromstring(xml_bytes)
    have = {v["id"] for v in playlist["videos"]}
    new = []
    for e in root.findall("a:entry", NS):
        vid = e.findtext("yt:videoId", namespaces=NS)
        title = e.findtext("a:title", namespaces=NS) or ""
        if vid and vid not in have:
            new.append({"id": vid, "t": title.strip()})
            have.add(vid)
    playlist["videos"] = new + playlist["videos"]
    return len(new)


def main(path="library.json"):
    with open(path, encoding="utf-8") as f:
        lib = json.load(f)
    added = 0
    for p in lib["playlists"]:
        try:
            n = merge(p, fetch(p["id"]))
        except Exception as exc:  # one bad feed should not stop the others
            print(f"skip {p['id']}: {exc}")
            continue
        if n:
            print(f"{p['title']}: +{n}")
        added += n
    if added:
        with open(path, "w", encoding="utf-8") as f:
            json.dump(lib, f, ensure_ascii=False, indent=1)
            f.write("\n")
    print(f"new videos: {added}")


if __name__ == "__main__":
    main(*sys.argv[1:])
