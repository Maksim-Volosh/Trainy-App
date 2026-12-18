#!/usr/bin/env python3
"""Put the downloaded videos where the app serves them: web/<our slug>.mp4, web/<our slug>.jpg (thumbnail) + web/index.json.

The `web` container mounts tools/animation_videos/web as /srv/exercise-videos.
Run again after more videos are downloaded; no rebuild is needed.
"""

import json
import re
import shutil
import subprocess
from pathlib import Path

HERE = Path(__file__).parent
SRC, DST = HERE / "videos", HERE / "web"
ours = json.loads((HERE / "our_exercises.json").read_text(encoding="utf-8"))
by_name = {re.sub(r'[\\/:*?"<>|]+', "-", e["name_ru"]).strip(): e["slug"] for e in ours}

# Our exercises that the collected set does not have: the video of a very similar one (our slug -> our name).
SUBSTITUTES = {
    "pendlay-row": "Тяга штанги в наклоне",
    "smith-row": "Тяга штанги в наклоне",
    "seated-bb-curl": "Подъем штанги на бицепс",
    "dips-triceps": "Отжимания на брусьях",
}

DST.mkdir(exist_ok=True)
slugs = []
for f in sorted(SRC.glob("*.mp4")):
    slug = by_name.get(f.stem)
    if slug:
        shutil.copyfile(f, DST / f"{slug}.mp4")
        # A still frame as the thumbnail for lists (square, centre crop).
        subprocess.run(
            ["ffmpeg", "-v", "error", "-y", "-ss", "1.5", "-i", str(f), "-frames:v", "1",
             "-vf", "crop=ih:ih,scale=200:200", "-q:v", "4", str(DST / f"{slug}.jpg")],
            check=True,
        )
        slugs.append(slug)
for slug, name in SUBSTITUTES.items():
    for ext in ("mp4", "jpg"):
        shutil.copyfile(DST / f"{by_name[name]}.{ext}", DST / f"{slug}.{ext}")
    slugs.append(slug)
(DST / "index.json").write_text(json.dumps(sorted(slugs)), encoding="utf-8")
print(f"{len(slugs)} videos linked to {DST}")
