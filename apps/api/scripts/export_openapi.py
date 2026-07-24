import json
from pathlib import Path

from app.main import app

output = Path(__file__).parents[3] / "packages" / "api-client" / "openapi.json"
output.parent.mkdir(parents=True, exist_ok=True)
output.write_text(json.dumps(app.openapi(), indent=2), encoding="utf-8")
print(output)
