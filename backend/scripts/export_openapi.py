"""Print the OpenAPI schema; the frontend types are generated from it."""

import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import create_app

print(json.dumps(create_app().openapi(), indent=2))
