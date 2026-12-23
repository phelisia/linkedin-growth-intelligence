"""Optional insert-only post import for load_linkedin_to_neon.py."""
import argparse
import csv
from datetime import datetime, timezone
import os
from pathlib import Path
import re
import sys
from urllib.parse import unquote

import psycopg
import yaml


def load_posts_only():
    parser = argparse.ArgumentParser(description="Insert new LinkedIn posts only")
    parser.add_argument("--posts-only", action="store_true", required=True)
    parser.add_argument("--shares-file", required=True, type=Path)
    parser.add_argument("--dry-run", action="store_true")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    source = args.shares_file if args.shares_file.is_absolute() else root / args.shares_file
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        if not {"ShareLink", "Date", "ShareCommentary"}.issubset(reader.fieldnames or []):
            raise ValueError("Shares CSV is missing required columns")
        rows = list(reader)
    if not rows:
        raise ValueError("Shares CSV is empty")

    def identify(url):
        decoded = unquote(url or "").strip()
        for pattern in (r"urn:li:(groupPost):(\d+-\d+)",
                        r"urn:li:(share|ugcPost|activity):(\d+)",
                        r"(share|ugcPost|activity)-(\d+)"):
            match = re.search(pattern, decoded)
            if match:
                return match.group(2), match.group(1)
        raise ValueError("Could not extract a post ID from a ShareLink")

    values = []
    seen = set()
    for row in rows:
        url = (row["ShareLink"] or "").strip()
        pid, kind = identify(url)
        if pid in seen:
            raise ValueError(f"Duplicate post ID in CSV: {pid}. Import cancelled.")
        seen.add(pid)
        stamp = (row["Date"] or "").strip()
        if not stamp:
            raise ValueError(f"Missing publication date for {pid}")
        date = datetime.fromisoformat(stamp.replace("Z", "+00:00"))
        if date.tzinfo is not None:
            date = date.astimezone(timezone.utc).replace(tzinfo=None)
        values.append((pid, kind, date, url, row["ShareCommentary"] or None))

    def resolve(value):
        if not isinstance(value, str):
            return value
        match = re.fullmatch(r"""\{\{\s*env_var\(\s*['"]([^'"]+)['"]\s*\)\s*\}\}""", value.strip())
        return os.environ[match.group(1)] if match else value

    profiles = yaml.safe_load((Path.home() / ".dbt/profiles.yml").read_text(encoding="utf-8"))
    profile = profiles["linkedin_intelligence"]
    config = profile["outputs"][profile.get("target", "dev")]
    connection = {k: resolve(config[k]) for k in ("host", "dbname", "user")}
    connection.update(password=resolve(config.get("password", config.get("pass"))),
                      port=int(resolve(config.get("port", 5432))),
                      sslmode=resolve(config.get("sslmode", "require")), connect_timeout=15)
    with psycopg.connect(**connection) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        if args.dry_run:
            conn.execute("SET TRANSACTION READ ONLY")
        existing = {r[0] for r in conn.execute(
            "SELECT post_id FROM raw.linkedin_posts WHERE post_id=ANY(%s)", (list(seen),)).fetchall()}
        pending = [value for value in values if value[0] not in existing]
        print(f"CSV rows: {len(values)} | Existing: {len(existing)} | New: {len(pending)}")
        if args.dry_run:
            print("Dry run complete. No database records changed.")
            return
        if conn.execute("""SELECT 1 FROM pg_trigger WHERE tgrelid='raw.linkedin_posts'::regclass
            AND NOT tgisinternal""").fetchone() or conn.execute("""SELECT 1 FROM pg_rules
            WHERE schemaname='raw' AND tablename='linkedin_posts'""").fetchone():
            raise RuntimeError("Unexpected post triggers or rules; import cancelled")
        inserted = 0
        for value in pending:
            result = conn.execute("""
                INSERT INTO raw.linkedin_posts (post_id,post_type,post_date,post_url,post_content)
                VALUES (%s,%s,%s,%s,%s)
                ON CONFLICT (post_id) DO NOTHING RETURNING post_id
            """, value).fetchone()
            inserted += result is not None
        print(f"Inserted: {inserted} | Existing records preserved: {len(existing)}")
    print("Post-only transaction committed.")


if __name__ == "__main__" and "--posts-only" in sys.argv:
    load_posts_only()
    sys.exit(0)

# Analytics-only and legacy modes follow.

"""Optional insert-only analytics path for load_linkedin_to_neon.py."""
import argparse
import csv
from datetime import datetime
from decimal import Decimal, InvalidOperation
import os
from pathlib import Path
import re
import sys

import psycopg
import yaml


def load_analytics_only():
    parser = argparse.ArgumentParser(description="Insert missing post analytics only")
    parser.add_argument("--analytics-only", action="store_true", required=True)
    parser.add_argument("--dry-run", action="store_true", help="Validate without database writes")
    args = parser.parse_args()
    root = Path(__file__).resolve().parent.parent
    source = root / "data/processed/post_analytics_parsed.csv"
    metrics = ["impressions", "reach", "reactions", "comments", "reposts", "saves",
               "sends", "followers_gained", "profile_viewers"]
    with source.open(encoding="utf-8-sig", newline="") as f:
        reader = csv.DictReader(f)
        required = {"post_id", *metrics}
        if not required.issubset(reader.fieldnames or []):
            raise ValueError("Analytics CSV is missing required columns")
        rows = list(reader)
    ids = [(r.get("post_id") or "").strip() for r in rows]
    if not rows or any(not pid for pid in ids) or len(set(ids)) != len(ids):
        raise ValueError("Analytics CSV is empty or has missing/duplicate post IDs")

    def metric(value):
        if value is None or not value.strip():
            return None
        try:
            number = Decimal(value.strip())
        except InvalidOperation as error:
            raise ValueError("Invalid metric value") from error
        if not number.is_finite() or number < 0 or number != number.to_integral_value():
            raise ValueError("Metrics must be non-negative integers or NULL")
        return int(number)

    values = []
    for pid, row in zip(ids, rows):
        stamp = (row.get("collected_at") or "").strip()
        timestamp = datetime.fromisoformat(stamp.replace("Z", "+00:00")) if stamp else None
        if timestamp is not None and timestamp.tzinfo is None:
            raise ValueError("Collection timestamp must include a timezone")
        values.append((pid, row.get("post_url") or None, *(metric(row.get(k)) for k in metrics),
                       timestamp, row.get("timestamp_source") or None))

    def resolve(value):
        if not isinstance(value, str):
            return value
        match = re.fullmatch(r"""\{\{\s*env_var\(\s*['"]([^'"]+)['"]\s*\)\s*\}\}""", value.strip())
        return os.environ[match.group(1)] if match else value

    profiles = yaml.safe_load((Path.home() / ".dbt/profiles.yml").read_text(encoding="utf-8"))
    profile = profiles["linkedin_intelligence"]
    config = profile["outputs"][profile.get("target", "dev")]
    connection = {k: resolve(config[k]) for k in ("host", "dbname", "user")}
    connection.update(password=resolve(config.get("password", config.get("pass"))),
                      port=int(resolve(config.get("port", 5432))),
                      sslmode=resolve(config.get("sslmode", "require")), connect_timeout=15)
    with psycopg.connect(**connection) as conn:
        conn.execute("SET TRANSACTION ISOLATION LEVEL REPEATABLE READ")
        if args.dry_run:
            conn.execute("SET TRANSACTION READ ONLY")
        parents = {r[0] for r in conn.execute(
            "SELECT post_id FROM raw.linkedin_posts WHERE post_id=ANY(%s)", (ids,)).fetchall()}
        missing = set(ids) - parents
        if missing:
            raise ValueError(f"{len(missing)} analytics IDs lack an inventory post; load cancelled")
        existing = {r[0] for r in conn.execute(
            "SELECT post_id FROM raw.linkedin_post_analytics WHERE post_id=ANY(%s)", (ids,)).fetchall()}
        pending = [v for v in values if v[0] not in existing]
        print(f"CSV rows: {len(values)} | Already present: {len(existing)} | Insert candidates: {len(pending)}")
        if args.dry_run:
            print("Dry run complete. No database records changed.")
            return
        triggers = conn.execute("""SELECT 1 FROM pg_trigger
            WHERE tgrelid='raw.linkedin_post_analytics'::regclass AND NOT tgisinternal""").fetchone()
        rules = conn.execute("""SELECT 1 FROM pg_rules
            WHERE schemaname='raw' AND tablename='linkedin_post_analytics'""").fetchone()
        if triggers or rules:
            raise RuntimeError("Unexpected analytics table triggers or rules; load cancelled")
        inserted = 0
        for value in pending:
            result = conn.execute("""
                INSERT INTO raw.linkedin_post_analytics
                    (post_id,post_url,impressions,reach,reactions,comments,reposts,saves,sends,
                     followers_gained,profile_viewers,collected_at,timestamp_source)
                VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s,%s)
                ON CONFLICT (post_id) DO NOTHING RETURNING post_id
            """, value).fetchone()
            inserted += result is not None
        print(f"Inserted: {inserted}; existing records preserved: {len(existing)}")
    print("Analytics-only transaction committed.")


if __name__ == "__main__" and "--analytics-only" in sys.argv:
    load_analytics_only()
    sys.exit(0)

# Legacy loader follows. Its default mode may update existing records.


from pathlib import Path
from urllib.parse import unquote
import re

import pandas as pd
import psycopg
import yaml


# ==================================================
# 1. PROJECT PATHS
# ==================================================

BASE_DIR = Path(__file__).resolve().parent.parent

SHARES_FILE = BASE_DIR / "data/raw/Shares_970632177.csv"
ANALYTICS_FILE = BASE_DIR / "data/processed/post_analytics_parsed.csv"


# ==================================================
# 2. EXTRACT POST IDENTIFIERS
# ==================================================

def extract_post_details(url):
    if pd.isna(url):
        return None, None

    decoded = unquote(str(url)).strip()

    group_match = re.search(
        r"urn:li:groupPost:(\d+-\d+)",
        decoded
    )
    if group_match:
        return group_match.group(1), "groupPost"

    regular_match = re.search(
        r"urn:li:(share|ugcPost):(\d+)",
        decoded
    )
    if regular_match:
        return regular_match.group(2), regular_match.group(1)

    activity_match = re.search(
        r"urn:li:activity:(\d+)",
        decoded
    )
    if activity_match:
        return activity_match.group(1), "activity"

    fallback_match = re.search(
        r"(share|ugcPost|activity)-(\d+)",
        decoded
    )
    if fallback_match:
        return fallback_match.group(2), fallback_match.group(1)

    return None, None


# ==================================================
# 3. READ POST INVENTORY
# ==================================================

if not SHARES_FILE.exists():
    raise FileNotFoundError(
        f"LinkedIn shares export not found: {SHARES_FILE}"
    )

shares = pd.read_csv(SHARES_FILE, dtype=str)

required_share_columns = [
    "ShareLink",
    "Date",
    "ShareCommentary",
]

missing_share_columns = [
    column
    for column in required_share_columns
    if column not in shares.columns
]

if missing_share_columns:
    raise ValueError(
        "Shares export is missing required columns: "
        f"{missing_share_columns}"
    )

details = shares["ShareLink"].apply(extract_post_details)

shares["post_id"] = details.apply(lambda x: x[0])
shares["post_type"] = details.apply(lambda x: x[1])

posts = pd.DataFrame({
    "post_id": shares["post_id"],
    "post_type": shares["post_type"],
    "post_date": pd.to_datetime(
        shares["Date"],
        errors="coerce",
        utc=True
    ),
    "post_url": shares["ShareLink"],
    "post_content": shares["ShareCommentary"],
})

# ==========================================
# VALIDATE AND FILTER HISTORICAL POSTS
# ==========================================

# A valid post must have both a LinkedIn post ID
# and its original ShareLink.
valid_posts = (
    posts["post_id"].notna()
    & posts["post_url"].notna()
    & posts["post_id"].astype("string").str.strip().ne("")
    & posts["post_url"].astype("string").str.strip().ne("")
)

rejected_count = int((~valid_posts).sum())

# Keep only rows that can be identified as actual posts.
posts = posts.loc[valid_posts].copy()

# Normalize IDs before checking uniqueness.
posts["post_id"] = posts["post_id"].astype(str).str.strip()

if posts["post_id"].duplicated().any():
    duplicates = posts.loc[
        posts["post_id"].duplicated(keep=False),
        "post_id"
    ].tolist()

    raise ValueError(
        f"Duplicate post IDs found in valid posts: {duplicates[:10]}"
    )

if posts.empty:
    raise ValueError("No valid posts found in the Shares export.")

print("\nPOST INVENTORY VALIDATION")
print("-------------------------")
print(f"Source rows: {len(shares)}")
print(f"Valid posts: {len(posts)}")
print(f"Excluded malformed rows: {rejected_count}")
print(f"Duplicate post IDs: {posts['post_id'].duplicated().sum()}")



# ==================================================
# 4. READ PRIVATE POST ANALYTICS
# ==================================================

if not ANALYTICS_FILE.exists():
    raise FileNotFoundError(
        f"Parsed analytics CSV not found: {ANALYTICS_FILE}"
    )

analytics = pd.read_csv(
    ANALYTICS_FILE,
    dtype={"post_id": str}
)

if analytics.empty:
    raise ValueError(
        "The analytics CSV contains no records. "
        "Nothing will be loaded."
    )

if "post_id" not in analytics.columns:
    raise ValueError(
        "The analytics CSV must contain a post_id column."
    )

if analytics["post_id"].isna().any():
    raise ValueError(
        "The analytics CSV contains missing post IDs."
    )

analytics["post_id"] = analytics["post_id"].astype(str)

if analytics["post_id"].duplicated().any():
    raise ValueError(
        "The analytics CSV contains duplicate post IDs. "
        "Resolve duplicates before loading."
    )

metrics = [
    "impressions",
    "reach",
    "reactions",
    "comments",
    "reposts",
    "saves",
    "sends",
    "followers_gained",
    "profile_viewers",
]

missing_metrics = [
    column
    for column in metrics
    if column not in analytics.columns
]

if missing_metrics:
    raise ValueError(
        "The analytics CSV is missing metric columns: "
        f"{missing_metrics}"
    )

# Convert metrics to nullable integers.
for column in metrics:
    analytics[column] = pd.to_numeric(
        analytics[column],
        errors="coerce"
    ).astype("Int64")

# Support older CSV files without timestamp fields.
# Missing timestamps remain missing; they are never invented.
if "collected_at" not in analytics.columns:
    analytics["collected_at"] = None

if "timestamp_source" not in analytics.columns:
    analytics["timestamp_source"] = None


# ==================================================
# 5. READ DBT CONNECTION CONFIGURATION
# ==================================================

profile_path = Path.home() / ".dbt/profiles.yml"

if not profile_path.exists():
    raise FileNotFoundError(
        f"dbt profiles file not found: {profile_path}"
    )

with open(profile_path, encoding="utf-8") as file:
    profiles = yaml.safe_load(file)

profile_name = "linkedin_intelligence"

if profile_name not in profiles:
    raise ValueError(
        f"Profile '{profile_name}' not found in {profile_path}"
    )

profile = profiles[profile_name]
target = profile.get("target", "dev")

if target not in profile.get("outputs", {}):
    raise ValueError(
        f"Target '{target}' not found in profile '{profile_name}'."
    )

config = profile["outputs"][target]

required_config_keys = [
    "host",
    "dbname",
    "user",
    "pass",
]

missing_config = [
    key
    for key in required_config_keys
    if not config.get(key)
]

if missing_config:
    raise ValueError(
        f"Missing database configuration values: {missing_config}"
    )


# ==================================================
# 6. CONNECT TO NEON
# ==================================================

connection = psycopg.connect(
    host=config["host"],
    port=config.get("port", 5432),
    dbname=config["dbname"],
    user=config["user"],
    password=config["pass"],
    sslmode="require",
)


# ==================================================
# 7. CREATE TABLES AND ENSURE TIMESTAMP COLUMNS
# ==================================================

try:
    with connection:
        with connection.cursor() as cursor:

            cursor.execute("""
                CREATE SCHEMA IF NOT EXISTS raw;
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS raw.linkedin_posts (
                    post_id TEXT PRIMARY KEY,
                    post_type TEXT,
                    post_date TIMESTAMP,
                    post_url TEXT,
                    post_content TEXT
                );
            """)

            cursor.execute("""
                CREATE TABLE IF NOT EXISTS raw.linkedin_post_analytics (
                    post_id TEXT PRIMARY KEY,
                    post_url TEXT,
                    impressions BIGINT,
                    reach BIGINT,
                    reactions BIGINT,
                    comments BIGINT,
                    reposts BIGINT,
                    saves BIGINT,
                    sends BIGINT,
                    followers_gained BIGINT,
                    profile_viewers BIGINT,
                    collected_at TIMESTAMPTZ,
                    timestamp_source TEXT
                );
            """)

            # Add the timestamp fields to an existing table
            # without deleting or rebuilding existing records.
            cursor.execute("""
                ALTER TABLE raw.linkedin_post_analytics
                ADD COLUMN IF NOT EXISTS collected_at TIMESTAMPTZ;
            """)

            cursor.execute("""
                ALTER TABLE raw.linkedin_post_analytics
                ADD COLUMN IF NOT EXISTS timestamp_source TEXT;
            """)

            # ==========================================
            # 8. INSERT OR UPDATE HISTORICAL POSTS
            # ==========================================

            for row in posts.itertuples(index=False):

                post_date = (
                    row.post_date.to_pydatetime()
                    if pd.notna(row.post_date)
                    else None
                )

                # Keep the original inventory date but store it
                # as a timezone-naive timestamp, matching the
                # existing raw.linkedin_posts table definition.
                if post_date is not None:
                    post_date = post_date.replace(tzinfo=None)

                post_content = (
                    row.post_content
                    if pd.notna(row.post_content)
                    else None
                )

                cursor.execute("""
                    INSERT INTO raw.linkedin_posts (
                        post_id,
                        post_type,
                        post_date,
                        post_url,
                        post_content
                    )
                    VALUES (%s, %s, %s, %s, %s)
                    ON CONFLICT (post_id)
                    DO UPDATE SET
                        post_type = EXCLUDED.post_type,
                        post_date = EXCLUDED.post_date,
                        post_url = EXCLUDED.post_url,
                        post_content = EXCLUDED.post_content;
                """, (
                    row.post_id,
                    row.post_type,
                    post_date,
                    row.post_url,
                    post_content,
                ))

            # ==========================================
            # 9. INSERT OR UPDATE PRIVATE ANALYTICS
            # ==========================================

            for _, row in analytics.iterrows():

                metric_values = [
                    int(row[column])
                    if pd.notna(row[column])
                    else None
                    for column in metrics
                ]

                # Only use a timestamp supplied by the collection
                # process or an existing timestamped CSV record.
                # Never substitute the current time for older data.
                collected_at = None

                if pd.notna(row["collected_at"]):
                    parsed_timestamp = pd.to_datetime(
                        row["collected_at"],
                        utc=True,
                        errors="coerce"
                    )

                    if pd.notna(parsed_timestamp):
                        collected_at = (
                            parsed_timestamp.to_pydatetime()
                        )

                timestamp_source = None

                if pd.notna(row["timestamp_source"]):
                    source_value = str(
                        row["timestamp_source"]
                    ).strip()

                    if source_value:
                        timestamp_source = source_value

                cursor.execute("""
                    INSERT INTO raw.linkedin_post_analytics (
                        post_id,
                        post_url,
                        impressions,
                        reach,
                        reactions,
                        comments,
                        reposts,
                        saves,
                        sends,
                        followers_gained,
                        profile_viewers,
                        collected_at,
                        timestamp_source
                    )
                    VALUES (
                        %s, %s, %s, %s, %s, %s, %s,
                        %s, %s, %s, %s, %s, %s
                    )
                    ON CONFLICT (post_id)
                    DO UPDATE SET
                        post_url = EXCLUDED.post_url,
                        impressions = EXCLUDED.impressions,
                        reach = EXCLUDED.reach,
                        reactions = EXCLUDED.reactions,
                        comments = EXCLUDED.comments,
                        reposts = EXCLUDED.reposts,
                        saves = EXCLUDED.saves,
                        sends = EXCLUDED.sends,
                        followers_gained = EXCLUDED.followers_gained,
                        profile_viewers = EXCLUDED.profile_viewers,
                        collected_at = COALESCE(
                            EXCLUDED.collected_at,
                            raw.linkedin_post_analytics.collected_at
                        ),
                        timestamp_source = COALESCE(
                            EXCLUDED.timestamp_source,
                            raw.linkedin_post_analytics.timestamp_source
                        );
                """, (
                    row["post_id"],
                    None,
                    *metric_values,
                    collected_at,
                    timestamp_source,
                ))

    print("\nLINKEDIN DATA LOADED INTO NEON")
    print("--------------------------------")
    print(f"Historical posts processed: {len(posts)}")
    print(f"Analytics records processed: {len(analytics)}")
    print("Schema: raw")
    print("Tables: linkedin_posts, linkedin_post_analytics")
    print("Timestamp columns: collected_at, timestamp_source")

except Exception:
    # The connection context rolls back an unsuccessful transaction.
    raise

finally:
    connection.close()
