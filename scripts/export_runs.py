import argparse
from pathlib import Path

from app.logger import export_runs


parser = argparse.ArgumentParser()
parser.add_argument("destination", type=Path)
parser.add_argument("--format", choices=("csv", "jsonl"), default="jsonl")
args = parser.parse_args()
print(f"Wyeksportowano {export_runs(args.destination, args.format)} rekordów")

