#!/usr/bin/env python3
"""
DiGi Hami - Verzeichnis der Animations-Galerie erzeugen -> extras/katalog.json
Die Web-Oberflaeche laedt es von GitHub ("Mehr Animationen"). Nach jedem neuen
GIF in extras/ oder data/gifs/ ausfuehren:  python3 tools/make_catalog.py
"""
import json
import os

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
out = []
for folder in ("extras", "data/gifs"):
    for n in sorted(os.listdir(os.path.join(ROOT, folder))):
        if n.endswith(".gif"):
            out.append({"name": n, "path": folder + "/" + n, "size": os.path.getsize(os.path.join(ROOT, folder, n))})
with open(os.path.join(ROOT, "extras", "katalog.json"), "w", newline="\n") as f:
    json.dump(out, f, indent=1)
    f.write("\n")
print("katalog.json:", len(out), "Animationen")
