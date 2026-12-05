#!/usr/bin/env python3
"""Runs inside GitHub Actions. Builds the newest weeks/*.json and lays the site out:

  /index.html, /en/index.html          public preview (latest week)
  /<year>-w<NN>-<token>/               VIP report, Italian
  /<year>-w<NN>-<token>/en/            VIP report, English

Images listed in the JSON with a "url" are downloaded here (GitHub runners can reach
the Discord CDN; Claude's workspace cannot). It reports whether this is the week's first
publish, so the workflow posts the Discord message only once.
"""
import glob, json, os, shutil, subprocess, sys, tempfile, urllib.request

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BASE = os.environ.get("SITE_BASE", "https://gianmarcomarzotto.com/currency").rstrip("/")


def out(k, v):
    gh = os.environ.get("GITHUB_OUTPUT")
    if gh:
        with open(gh, "a") as f:
            f.write(f"{k}={v}\n")


files = sorted(glob.glob(os.path.join(ROOT, "weeks", "*.json")))
if not files:
    sys.exit("no weeks/*.json")
path = files[-1]
D = json.load(open(path, encoding="utf-8"))
slug = f"{D['year']}-w{int(D['week']):02d}-{D['token']}"
first_publish = not os.path.isdir(os.path.join(ROOT, slug))

tmp = tempfile.mkdtemp()
imgs = []
for i, im in enumerate(D.get("images") or [], 1):
    if im.get("url"):
        ext = os.path.splitext(im["url"].split("?")[0])[1] or ".png"
        dst = os.path.join(tmp, f"img{i}{ext}")
        req = urllib.request.Request(im["url"], headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=60) as r, open(dst, "wb") as f:
            f.write(r.read())
        imgs.append(dst)
    elif im.get("file") and os.path.exists(os.path.join(ROOT, "assets", im["file"])):
        imgs.append(os.path.join(ROOT, "assets", im["file"]))

dist = os.path.join(tmp, "dist")
cmd = [sys.executable, os.path.join(ROOT, "tools", "build.py"), path, "--out", dist,
       "--vip-url", f"{BASE}/{slug}", "--preview-url", BASE]
if imgs:
    cmd += ["--images", *imgs]
subprocess.run(cmd, check=True)

# VIP folder
shutil.rmtree(os.path.join(ROOT, slug), ignore_errors=True)
shutil.copytree(os.path.join(dist, "vip"), os.path.join(ROOT, slug))
# public preview at the root
shutil.copyfile(os.path.join(dist, "preview", "index.html"), os.path.join(ROOT, "index.html"))
os.makedirs(os.path.join(ROOT, "en"), exist_ok=True)
shutil.copyfile(os.path.join(dist, "preview", "en", "index.html"), os.path.join(ROOT, "en", "index.html"))

out("slug", slug)
out("first", "true" if first_publish else "false")
print("published", slug, "first:", first_publish)
