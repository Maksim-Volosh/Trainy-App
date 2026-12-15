#!/usr/bin/env python3
"""Download exercise videos from gloox.app (with the owner's consent) for a closed visual test.

Each video is saved as "<our exercise name>.mp4", where the name is matched
against our library (our_exercises.json: slug, name_ru, equipment).
Exercises with the "bands" equipment are skipped: they are not in the app.
Unmatched exercises are listed in report.md, never guessed.

Examples:
  python collect_videos.py                                  # chest + barbell (trial)
  python collect_videos.py --groups chest --equipment all   # one whole group
  python collect_videos.py --groups all --equipment all     # everything except bands
"""

from __future__ import annotations

import argparse
import json
import re
import sys
import time
from pathlib import Path
from urllib.parse import urljoin

import requests
from bs4 import BeautifulSoup

BASE = "https://gloox.app"
ALL_GROUPS = ["chest", "back", "legs", "shoulders", "biceps", "triceps", "glutes", "abs", "forearms", "calves"]
ALL_EQUIPMENT = ["barbell", "dumbbells", "machines", "cable", "bodyweight", "smith-machine", "pull-up-bar", "exercise-ball", "cardio-machines"]  # no "bands" on purpose
HEADERS = {"User-Agent": "Mozilla/5.0 (compatible; exercise-collector)"}
HERE = Path(__file__).parent


def norm(text: str) -> str:
    text = text.lower().replace("ё", "е")
    return re.sub(r"[^0-9a-zа-я]+", " ", text).strip()


class Fetcher:
    def __init__(self, delay: float) -> None:
        self.delay = delay
        self.session = requests.Session()
        self.session.headers.update(HEADERS)
        self._last = 0.0

    def _wait(self) -> None:
        wait = self.delay - (time.monotonic() - self._last)
        if wait > 0:
            time.sleep(wait)

    def get(self, url: str) -> requests.Response:
        for attempt in range(3):
            self._wait()
            try:
                resp = self.session.get(url, timeout=60)
                self._last = time.monotonic()
                if resp.status_code == 404:
                    raise FileNotFoundError(url)
                resp.raise_for_status()
                return resp
            except FileNotFoundError:
                raise
            except requests.RequestException as exc:
                self._last = time.monotonic()
                if attempt == 2:
                    raise
                print(f"  retry {url}: {exc}", file=sys.stderr)
                time.sleep(2 * (attempt + 1))
        raise RuntimeError("unreachable")

    def html(self, url: str) -> str:
        resp = self.get(url)
        resp.encoding = "utf-8"
        return resp.text


def list_slugs(fetcher: Fetcher, url: str) -> list[str]:
    slugs: list[str] = []
    seen: set[str] = set()
    while url and url not in seen:
        seen.add(url)
        try:
            soup = BeautifulSoup(fetcher.html(url), "html.parser")
        except FileNotFoundError:
            print(f"  no such page: {url}", file=sys.stderr)
            break
        for a in soup.select('a[href^="/ru/exercise/"]'):
            slug = a["href"].rstrip("/").rsplit("/", 1)[-1]
            if slug not in slugs:
                slugs.append(slug)
        nxt = soup.select_one('link[rel="next"], a[rel="next"]')
        url = urljoin(url, nxt["href"]) if nxt and nxt.get("href") else ""
    return slugs


def parse_page(html: str) -> tuple[str, list[str]]:
    soup = BeautifulSoup(html, "html.parser")
    h1 = soup.find("h1")
    title = h1.get_text().strip() if h1 else ""
    videos: list[str] = []
    for v in soup.find_all("video"):
        srcs = [v.get("src")] + [s.get("src") for s in v.find_all("source")]
        for src in srcs:
            if src and src not in videos:
                videos.append(src)
    return title, videos


def safe_name(name: str) -> str:
    return re.sub(r'[\\/:*?"<>|]+', "-", name).strip()


def main() -> int:
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    p.add_argument("--groups", default="chest", help="comma list of muscle groups, or 'all'")
    p.add_argument(
        "--equipment",
        default="barbell",
        help="comma list (barbell,dumbbells,machines,cable,bodyweight); 'all' = every equipment except bands",
    )
    p.add_argument("--delay", type=float, default=1.0, help="pause between requests, seconds")
    p.add_argument("--limit", type=int, default=0, help="max exercises per group (for tests)")
    p.add_argument("--out", type=Path, default=HERE / "videos", help="output folder")
    p.add_argument("--sitemap", action="store_true", help="take every exercise page from sitemap.xml instead of the group pages")
    p.add_argument("--dry-run", action="store_true", help="only match names, download nothing")
    args = p.parse_args()

    groups = ALL_GROUPS if args.groups == "all" else [g.strip() for g in args.groups.split(",") if g.strip()]
    equipment = ALL_EQUIPMENT if args.equipment == "all" else [e.strip() for e in args.equipment.split(",") if e.strip()]
    if "bands" in equipment:
        equipment.remove("bands")

    ours = json.loads((HERE / "our_exercises.json").read_text(encoding="utf-8"))
    by_key = {norm(e["name_ru"]): e for e in ours}

    fetcher = Fetcher(args.delay)
    args.out.mkdir(parents=True, exist_ok=True)

    seen: dict[str, dict] = {}  # gloox slug -> info
    cache_path = HERE / "pages_cache.json"
    cache: dict[str, dict] = json.loads(cache_path.read_text(encoding="utf-8")) if cache_path.exists() else {}

    def load(slug: str, group: str) -> None:
        if slug not in cache:
            print(f"  page {slug}")
            title, videos = parse_page(fetcher.html(f"{BASE}/ru/exercise/{slug}/"))
            cache[slug] = {"slug": slug, "title": title, "videos": videos}
            cache_path.write_text(json.dumps(cache, ensure_ascii=False), encoding="utf-8")
        seen[slug] = {**cache[slug], "group": group}

    if args.sitemap:
        xml = fetcher.html(f"{BASE}/sitemap.xml")
        sm = list(dict.fromkeys(re.findall(r"{}/ru/exercise/([^/<]+)/?<".format(re.escape(BASE)), xml)))
        print(f"sitemap: {len(sm)} exercise pages")
        for slug in sm[: args.limit or None]:
            load(slug, "sitemap")
        groups = []
    for group in groups:
        slugs: list[str] = []
        for eq in equipment:
            found = list_slugs(fetcher, f"{BASE}/ru/exercises/{group}/{eq}/")
            print(f"{group}/{eq}: {len(found)} exercises")
            slugs += [s for s in found if s not in slugs]
        if args.limit:
            slugs = slugs[: args.limit]
        for slug in slugs:
            if slug in seen:
                continue
            load(slug, group)

    downloaded, skipped_existing = 0, 0
    unmatched, no_video, duplicates = [], [], []
    used: dict[str, str] = {}
    for info in seen.values():
        match = by_key.get(norm(info["title"]))
        if not match:
            unmatched.append(info)
            continue
        if not info["videos"]:
            no_video.append(info)
            continue
        name = match["name_ru"]
        if name in used:
            duplicates.append((info["slug"], used[name], name))
            continue
        used[name] = info["slug"]
        for i, url in enumerate(info["videos"], 1):
            fname = safe_name(name) + (".mp4" if i == 1 else f"_{i}.mp4")
            path = args.out / fname
            if path.exists() and path.stat().st_size > 0:
                skipped_existing += 1
                continue
            if args.dry_run:
                continue
            resp = fetcher.get(url)
            tmp = path.with_suffix(".part")
            tmp.write_bytes(resp.content)
            tmp.rename(path)
            downloaded += 1
            print(f"  saved {fname} ({len(resp.content) // 1024} KB)")

    files = [f for f in args.out.glob("*.mp4")]
    size_mb = sum(f.stat().st_size for f in files) / 1024 / 1024
    lines = [
        f"Pages seen: {len(seen)}; matched to our library: {len(used)}",
        f"Downloaded now: {downloaded}; already there: {skipped_existing}",
        f"Files in folder: {len(files)}, {size_mb:.1f} MB",
        f"Not matched to our library: {len(unmatched)}",
        *[f"  - {u['title']} ({u['slug']})" for u in unmatched],
        f"Matched but no video on the page: {len(no_video)}",
        *[f"  - {u['title']} ({u['slug']})" for u in no_video],
        f"Two pages for one of our exercises: {len(duplicates)}",
        *[f"  - {s} duplicates {o} -> {n}" for s, o, n in duplicates],
    ]
    report = "\n".join(lines)
    print("\n" + report)
    if not args.dry_run:
        (args.out.parent / "report.md").write_text(report + "\n", encoding="utf-8")
    return 0


if __name__ == "__main__":
    sys.exit(main())
