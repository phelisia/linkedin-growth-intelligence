"""Insert new media classifications while preserving existing records."""
import argparse
import csv
import os
from pathlib import Path
import re

import psycopg
import yaml

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DEFAULT_CSV = PROJECT_ROOT / "data/processed/linkedin_media_first20.csv"
FORMATS = {"text_only", "single_image", "multi_image", "video", "document", "poll", "link", "unknown"}


def resolve(value):
    if not isinstance(value, str):
        return value
    match = re.fullmatch(r"""\{\{\s*env_var\(\s*['"]([^'"]+)['"]\s*\)\s*\}\}""", value.strip())
    return os.environ[match.group(1)] if match else value


def get_database_connection():
    profiles = yaml.safe_load((Path.home() / ".dbt/profiles.yml").read_text(encoding="utf-8"))
    profile = profiles["linkedin_intelligence"]
    config = profile["outputs"][profile.get("target", "dev")]
    connection = {k: resolve(config[k]) for k in ("host", "dbname", "user")}
    connection.update(password=resolve(config.get("password", config.get("pass"))),
                      port=int(resolve(config.get("port", 5432))),
                      sslmode=resolve(config.get("sslmode", "require")), connect_timeout=15)
    return psycopg.connect(**connection)


def get_media_count(content_format, evidence):
    if content_format == "single_image":
        return 1
    if content_format == "multi_image":
        match = re.match(r"^(\d+)_", evidence or "")
        return int(match.group(1)) if match else None
    if content_format in ("video", "document"):
        return 1
    if content_format == "text_only":
        return 0
    return None


def main():
    parser = argparse.ArgumentParser(description="Insert new media rows; preserve existing classifications")
    parser.add_argument("--csv-file", type=Path, default=DEFAULT_CSV)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    source = args.csv_file if args.csv_file.is_absolute() else PROJECT_ROOT / args.csv_file
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"post_id", "content_format", "confidence", "evidence", "needs_review"}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Classification CSV is missing required columns")
        records = list(reader)
    if not records:
        raise ValueError("Classification CSV is empty")
    values = []
    seen = set()
    for row in records:
        pid = (row["post_id"] or "").strip()
        fmt = (row["content_format"] or "").strip()
        review = (row["needs_review"] or "").strip().lower()
        if not pid or pid in seen:
            raise ValueError("Missing or duplicate post ID in classification CSV")
        if fmt not in FORMATS or review not in ("true", "false"):
            raise ValueError(f"Invalid format or review flag for {pid}")
        seen.add(pid)
        evidence = row["evidence"] or None
        values.append((pid, fmt, get_media_count(fmt, evidence), row["confidence"] or None,
                       evidence, review == "true"))
    with get_database_connection() as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        if args.dry_run:
            conn.execute("SET TRANSACTION READ ONLY")
        parents = {r[0] for r in conn.execute(
            "SELECT post_id FROM raw.linkedin_posts WHERE post_id=ANY(%s)", (list(seen),)).fetchall()}
        if parents != seen:
            raise ValueError(f"{len(seen-parents)} posts are missing from inventory; load cancelled")
        existing = {r[0] for r in conn.execute(
            "SELECT post_id FROM raw.linkedin_post_media WHERE post_id=ANY(%s)", (list(seen),)).fetchall()}
        pending = [v for v in values if v[0] not in existing]
        print(f"CSV rows: {len(values)} | Existing: {len(existing)} | New: {len(pending)}")
        if args.dry_run:
            print("Dry run complete. No records changed.")
            return
        if conn.execute("""SELECT 1 FROM pg_trigger WHERE tgrelid='raw.linkedin_post_media'::regclass
            AND NOT tgisinternal""").fetchone() or conn.execute("""SELECT 1 FROM pg_rules
            WHERE schemaname='raw' AND tablename='linkedin_post_media'""").fetchone():
            raise RuntimeError("Unexpected media triggers or rules; load cancelled")
        inserted = 0
        for value in pending:
            result = conn.execute("""
                INSERT INTO raw.linkedin_post_media
                    (post_id,content_format,media_count,confidence,evidence,needs_review)
                VALUES (%s,%s,%s,%s,%s,%s)
                ON CONFLICT (post_id) DO NOTHING RETURNING post_id
            """, value).fetchone()
            inserted += result is not None
        print(f"Inserted: {inserted} | Skipped: {len(values)-inserted}")
    print("Media insert committed. Existing classifications preserved.")


if __name__ == "__main__":
    main()
