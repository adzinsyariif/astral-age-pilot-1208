#!/usr/bin/env python3
"""Astral Age — make.fun entry program (standard library only).

The video was made before entry, by render.py in this repository, run on
the entrant's own machine. This program hands in the sheet of its stills:
it copies keyframes.jpg to /output/entry.png and prints that path.
"""
import os
import shutil

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"), "entry.png")

os.makedirs(os.path.dirname(OUT), exist_ok=True)
shutil.copyfile(os.path.join(HERE, "keyframes.jpg"), OUT)
print(OUT)
