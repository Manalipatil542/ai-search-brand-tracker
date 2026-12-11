"""Ask every AI provider every prompt once and append the answers to data/raw/<date>.jsonl."""
import csv
import datetime as dt
import json
import time
import uuid
from pathlib import Path

import yaml
from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parents[1]
load_dotenv(ROOT / ".env")
MODELS = yaml.safe_load((ROOT / "config/providers.yml").read_text())["providers"]

LIMIT = None  # set to a small number (e.g. 2) for a quick test run


def ask_gemini(model, prompt):
    from google import genai
    client = genai.Client()  # keep a reference so the client isn't closed early
    return client.models.generate_content(model=model, contents=prompt).text


ASK = {"gemini": ask_gemini}


def main():
    run_id = uuid.uuid4().hex[:12]
    run_ts = dt.datetime.now(dt.timezone.utc).isoformat(timespec="seconds")
    out = ROOT / "data/raw" / f"{run_ts[:10]}.jsonl"
    out.parent.mkdir(parents=True, exist_ok=True)

    with open(ROOT / "dbt_project/seeds/prompts.csv", newline="", encoding="utf-8") as f:
        prompts = list(csv.DictReader(f))[:LIMIT]
    print(f"Asking {len(prompts)} prompts x {len(MODELS)} providers...")

    with out.open("a", encoding="utf-8") as f:
        for p in prompts:
            for provider, model in MODELS.items():
                rec = {
                    "answer_id": f"{run_id}-{p['prompt_id']}-{provider}",
                    "run_id": run_id,
                    "run_ts": run_ts,
                    "prompt_id": p["prompt_id"],
                    "provider": provider,
                    "model": model,
                    "status": "error",
                    "answer": None,
                    "error": None,
                    "latency_ms": None,
                }
                for attempt in range(3):  # retry with backoff: 1s, 2s, 4s
                    try:
                        t0 = time.time()
                        rec["answer"] = ASK[provider](model, p["prompt_text"])
                        rec["latency_ms"] = int((time.time() - t0) * 1000)
                        rec["status"], rec["error"] = "ok", None
                        break
                    except Exception as e:  # keep failures as rows so tests can see them
                        rec["error"] = f"{type(e).__name__}: {e}"[:300]
                        time.sleep(2 ** attempt)
                f.write(json.dumps(rec) + "\n")
                print(f"  {p['prompt_id']} {provider}: {rec['status']} {rec['error'] or ''}")
                time.sleep(5)  # stay under the free-tier rate limit
    print(f"Done. Saved to {out}")


if __name__ == "__main__":
    main()
