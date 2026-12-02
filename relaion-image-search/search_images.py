"""
Re-LAION image search

Searches random chunks of the Re-LAION-2B multilingual dataset for captions
matching a word, then downloads the matching images.

Usage:
    python search_images.py [word] [count] [mode]

    word   Word to search for (empty string = no filter)
    count  Number of images to download (default: 100)
    mode   1 = caption is ONLY the word
           2 = whole word inside a sentence (default, excludes e.g. "smoothie")
           3 = any caption containing the text (includes e.g. "smoothie")
"""

import os
import sys
import csv
import ssl
import random
import re
import urllib.request

import pyarrow.parquet as pq
import pyarrow.compute as pc
from huggingface_hub import HfApi, HfFileSystem

REPO = "laion/relaion2B-multi-research"
MAX_CHUNKS = 80          # safety limit on how many chunks to scan
DOWNLOAD_TIMEOUT = 10    # seconds per image

word = sys.argv[1] if len(sys.argv) > 1 else ""
target = int(sys.argv[2]) if len(sys.argv) > 2 and sys.argv[2] else 100
mode = sys.argv[3] if len(sys.argv) > 3 and sys.argv[3] else "2"

# Output folder: <word>, <word>_only, <word>_contains, or "images" without a word
suffix = {"1": "_only", "2": "", "3": "_contains"}.get(mode, "")
out_dir = os.path.abspath(word + suffix if word else "images")
os.makedirs(out_dir, exist_ok=True)
csv_path = os.path.join(out_dir, "captions.csv")
print("Saving to:", out_dir, flush=True)

# Skip images already downloaded into this folder
seen, existing = set(), 0
if os.path.exists(csv_path):
    with open(csv_path, encoding="utf-8") as fh:
        for row in csv.DictReader(fh):
            seen.add(row["url"])
            existing += 1
    print(f"Folder already has {existing} images; new ones will be added.", flush=True)


def apply_filter(table, col):
    """Keep only rows whose caption matches the word, according to the mode."""
    if not word:
        return table
    w = re.escape(word)
    if mode == "1":
        mask = pc.match_substring_regex(table[col], pattern=r"^\s*" + w + r"\s*[.!?]*\s*$", ignore_case=True)
    elif mode == "3":
        mask = pc.match_substring(table[col], pattern=word, ignore_case=True)
    else:
        mask = pc.match_substring_regex(table[col], pattern=r"\b" + w + r"\b", ignore_case=True)
    return table.filter(pc.fill_null(mask, False))


fs = HfFileSystem()
files = [f for f in HfApi().list_repo_files(REPO, repo_type="dataset") if f.endswith(".parquet")]

need = target * 3                  # extra margin because many URLs are dead
per_chunk = max(5, need // 10)     # take only a few rows per chunk for variety
candidates, attempts = [], 0
text_col = url_col = None

print("\nSearching random chunks of the dataset...", flush=True)
while len(candidates) < need and attempts < MAX_CHUNKS:
    attempts += 1
    f = random.choice(files)
    pf = pq.ParquetFile(fs.open(f"datasets/{REPO}/{f}"))
    if text_col is None:
        names = pf.schema_arrow.names
        text_col = next(c for c in names if c.lower() in ("text", "caption"))
        url_col = next(c for c in names if c.lower() == "url")
    rg = random.randrange(pf.num_row_groups)
    print(f"[{attempts}] file {files.index(f) + 1}/{len(files)}, chunk {rg + 1}/{pf.num_row_groups} ...",
          end=" ", flush=True)

    table = apply_filter(pf.read_row_group(rg, columns=[url_col, text_col]), text_col)
    pairs = [(u, c) for u, c in zip(table[url_col].to_pylist(), table[text_col].to_pylist())
             if u and u not in seen]
    random.shuffle(pairs)
    take = pairs[:per_chunk]
    for u, _ in take:
        seen.add(u)
    candidates.extend(take)
    print(f"{len(pairs)} matches, took {len(take)} (total {len(candidates)})", flush=True)

if not candidates:
    sys.exit("No matches found. Try another word or another search mode.")

# Many old image hosts have broken certificates; we only download public images.
ctx = ssl.create_default_context()
ctx.check_hostname = False
ctx.verify_mode = ssl.CERT_NONE


def detect_ext(data):
    """Detect the image format from its first bytes."""
    if data[:3] == b"\xff\xd8\xff":
        return ".jpg"
    if data[:8] == b"\x89PNG\r\n\x1a\n":
        return ".png"
    if data[:4] == b"RIFF" and data[8:12] == b"WEBP":
        return ".webp"
    if data[:3] == b"GIF":
        return ".gif"
    return None


print("\nDownloading images...\n", flush=True)
random.shuffle(candidates)
saved, fails = [], 0
for url, caption in candidates:
    if len(saved) >= target:
        break
    try:
        req = urllib.request.Request(url, headers={"User-Agent": "Mozilla/5.0"})
        with urllib.request.urlopen(req, timeout=DOWNLOAD_TIMEOUT, context=ctx) as resp:
            data = resp.read()
        ext = detect_ext(data)
        if not ext:
            raise ValueError("not an image")
        name = f"{existing + len(saved) + 1:04d}{ext}"
        with open(os.path.join(out_dir, name), "wb") as fh:
            fh.write(data)
        saved.append((name, url, caption))
        print(f"[{len(saved)}/{target}] {name}", flush=True)
    except Exception:
        fails += 1

new_file = not os.path.exists(csv_path)
with open(csv_path, "a", newline="", encoding="utf-8") as fh:
    writer = csv.writer(fh)
    if new_file:
        writer.writerow(["file", "url", "caption"])
    writer.writerows(saved)

print(f"\nDone: {len(saved)} new images, {fails} failed downloads.")
print("Folder:", out_dir)

if sys.platform == "win32":
    os.startfile(out_dir)
