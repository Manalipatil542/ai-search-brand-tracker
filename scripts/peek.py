"""Print the saved answers so you can read them."""
import json
from pathlib import Path

raw = Path(__file__).resolve().parents[1] / "data" / "raw"
files = sorted(raw.glob("*.jsonl"))
print("files found:", [f.name for f in files])
for path in files:
    with open(path, encoding="utf-8") as f:
        for line in f:
            r = json.loads(line)
            print("=" * 80)
            print(r["prompt_id"], r["provider"], r["status"])
            print((r["answer"] or r["error"])[:800])
