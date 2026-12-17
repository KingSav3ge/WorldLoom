"""Fallback: load a Kickstarter backer report from the command line (the admin page is the normal way).

    cd /app/Emergent/backend && python ../scripts/import_backers.py report.csv \
        --ref "Backer Number" --name "Backer Name" --email "Email" --reward "Reward Title" \
        [--claim-email "Survey: claim email"] [--credits "Survey: credits name"] [--dry-run]

Rewards are matched to tiers by name or CA$ price; unmatched rewards are listed and skipped.
Loading the same report twice changes nothing. The report is read once and never copied or logged.
Run it only on the server, never with a real report inside the repository.
"""
import argparse
import asyncio
import csv
import os
import sys
from collections import Counter

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend"))
from dotenv import load_dotenv  # noqa: E402

load_dotenv(os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "backend", ".env"))
import backers  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("report")
    ap.add_argument("--ref"); ap.add_argument("--name"); ap.add_argument("--email", required=True); ap.add_argument("--reward", required=True)
    ap.add_argument("--claim-email"); ap.add_argument("--credits"); ap.add_argument("--dry-run", action="store_true")
    a = ap.parse_args()
    with open(a.report, newline="", encoding="utf-8-sig") as f:
        rows = list(csv.DictReader(f))
    out, unmatched = [], Counter()
    for r in rows:
        tier = backers._guess_tier(r.get(a.reward, ""))
        if not tier:
            unmatched[r.get(a.reward, "")] += 1
            continue
        out.append({"backer_ref": r.get(a.ref) if a.ref else None, "backer_name": r.get(a.name, "") if a.name else "",
                    "pledge_email": (r.get(a.claim_email) if a.claim_email else "") or r.get(a.email, ""), "tier": tier,
                    "credits_name": (r.get(a.credits) or None) if a.credits else None})
    print("Per tier:", dict(Counter(x["tier"] for x in out)))
    if unmatched:
        print("Skipped, reward not matched to a tier:", dict(unmatched))
    if a.dry_run:
        print(f"Dry run: {len(out)} rows would be loaded.")
        return
    print("New pledges loaded:", asyncio.run(backers.import_rows(out, by="import script")))


if __name__ == "__main__":
    main()
