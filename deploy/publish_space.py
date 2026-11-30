"""Publish deploy/space/ to a free Hugging Face Space, if this Mac is logged in to Hugging Face.

One-time setup (you do this yourself): create a free account at huggingface.co, make a token with
"write" access (Settings > Access Tokens), then run:   .venv/bin/hf auth login
Usage: python deploy/publish_space.py [--name roadguard-ai]
"""
import argparse, sys
from pathlib import Path
from huggingface_hub import HfApi

ap = argparse.ArgumentParser(); ap.add_argument("--name", default="roadguard-ai"); a = ap.parse_args()
folder = Path(__file__).resolve().parent / "space"
if not (folder / "weights" / "best.pt").exists():
    sys.exit("deploy/space is not built yet: run deploy/build_space.sh first")
api = HfApi()
try:
    user = api.whoami()["name"]
except Exception:
    print("SKIPPED: not logged in to Hugging Face on this Mac (run: .venv/bin/hf auth login)")
    sys.exit(0)
repo = f"{user}/{a.name}"
api.create_repo(repo, repo_type="space", space_sdk="docker", exist_ok=True)
api.upload_folder(folder_path=str(folder), repo_id=repo, repo_type="space", commit_message="Deploy RoadGuard AI")
url = f"https://huggingface.co/spaces/{repo}"
print("PUBLISHED:", url, "(the first build takes about 5-10 minutes)")
Path(__file__).resolve().parent.joinpath("space_url.txt").write_text(url + "\n")
