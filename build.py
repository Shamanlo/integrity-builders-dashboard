"""Inline the newest snapshot-*.json into template.html and write site/index.html (what Cloudflare serves)."""
import glob, json, os
root = os.path.dirname(os.path.abspath(__file__))
snap = sorted(glob.glob(os.path.join(root, "snapshot-*.json")))[-1]
data = json.dumps(json.load(open(snap)), separators=(",", ":")).replace("</", "<\\/")
html = open(os.path.join(root, "template.html")).read().replace("__DATA__", data)
os.makedirs(os.path.join(root, "site"), exist_ok=True)
open(os.path.join(root, "site", "index.html"), "w").write(html)
open(os.path.join(root, "site", "_headers"), "w").write("/*\n  X-Robots-Tag: noindex, nofollow\n")
print("built site/index.html from", os.path.basename(snap), len(html), "bytes")
