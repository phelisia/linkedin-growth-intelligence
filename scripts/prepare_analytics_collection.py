"""Build a recurring analytics queue from Neon. Database access is read-only."""
import argparse
from datetime import date
import os
from pathlib import Path
import re
from urllib.parse import unquote

import pandas as pd
import psycopg
import yaml

BASE = Path(__file__).resolve().parent.parent


def extract_post_id(url):
    if pd.isna(url):
        return None
    decoded = unquote(str(url))
    for pattern in (
        r"urn:li:groupPost:(\d+-\d+)",
        r"urn:li:(?:share|ugcPost|activity):(\d+)",
        r"(?:share|ugcPost|activity)-(\d+)",
    ):
        match = re.search(pattern, decoded)
        if match:
            return match.group(1)
    return None


def resolve_env(value):
    if not isinstance(value, str):
        return value
    match = re.fullmatch(r"""\{\{\s*env_var\(\s*['"]([^'"]+)['"]\s*\)\s*\}\}""", value.strip())
    if match:
        return os.environ[match.group(1)]
    return value


def fetch_posts():
    profiles = yaml.safe_load((Path.home() / ".dbt/profiles.yml").read_text(encoding="utf-8"))
    profile = profiles["linkedin_intelligence"]
    config = profile["outputs"][profile.get("target", "dev")]
    connection = {key: resolve_env(config[key]) for key in ("host", "dbname", "user")}
    connection.update(
        password=resolve_env(config.get("password", config.get("pass"))),
        port=int(resolve_env(config.get("port", 5432))),
        sslmode=resolve_env(config.get("sslmode", "require")),
        connect_timeout=15,
    )
    with psycopg.connect(**connection) as conn:
        conn.execute("SET TRANSACTION READ ONLY")
        rows = conn.execute("""
            SELECT p.post_id, p.post_url, p.post_date,
                   EXISTS (SELECT 1 FROM raw.linkedin_post_analytics a WHERE a.post_id=p.post_id)
            FROM raw.linkedin_posts p
            ORDER BY p.post_date DESC NULLS LAST, p.post_id
        """).fetchall()
    return rows


def read_ids(path):
    if not path.exists():
        return set()
    frame = pd.read_csv(path, dtype=str)
    if "post_id" not in frame:
        raise ValueError(f"Missing post_id column in {path}")
    return set(frame["post_id"].dropna().str.strip())


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--dry-run", action="store_true", help="Show counts without writing the queue")
    parser.add_argument("--project-root", type=Path, default=BASE)
    parser.add_argument("--since", type=date.fromisoformat, help="Include posts published on or after YYYY-MM-DD")
    args = parser.parse_args()
    processed = args.project_root / "data/processed"
    local = read_ids(processed / "post_analytics_parsed.csv")
    html = read_ids(processed / "html_analytics_matched.csv")
    unavailable_file = processed / "unavailable_analytics.csv"
    unavailable = read_ids(unavailable_file)
    checked = {}
    if unavailable_file.exists():
        frame = pd.read_csv(unavailable_file, dtype=str)
        if "checked_at" in frame:
            checked = dict(zip(frame["post_id"], frame["checked_at"]))
    records = []
    for pid, url, post_date, in_db in fetch_posts():
        if args.since and (post_date is None or post_date.date() < args.since):
            continue
        if in_db or pid in local or pid in html:
            status = "collected"
        elif pid in unavailable:
            status = "unavailable"
        elif not url:
            status = "missing_url"
        else:
            status = "pending"
        records.append(dict(post_id=pid, post_url=url, post_date=post_date,
                            status=status, checked_at=checked.get(pid)))
    queue = pd.DataFrame(records, columns=["post_id", "post_url", "post_date", "status", "checked_at"])
    if not queue["post_id"].is_unique:
        raise ValueError("Duplicate post IDs in Neon inventory")
    print("Total posts:", len(queue))
    print("Collection status:", queue["status"].value_counts().to_dict())
    if not args.dry_run:
        processed.mkdir(parents=True, exist_ok=True)
        destination = processed / "analytics_collection_queue.csv"
        temporary = destination.with_suffix(".tmp")
        queue.to_csv(temporary, index=False)
        temporary.replace(destination)
        print("Queue saved:", destination)


if __name__ == "__main__":
    main()
