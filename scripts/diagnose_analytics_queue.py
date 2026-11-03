from pathlib import Path
from urllib.parse import unquote
import re
import pandas as pd

BASE = Path(__file__).resolve().parent.parent

SHARES_FILE = BASE / "data/raw/Shares_970632177.csv"
PARSED_FILE = BASE / "data/processed/post_analytics_parsed.csv"
HTML_FILE = BASE / "data/processed/html_analytics_matched.csv"
QUEUE_FILE = BASE / "data/processed/analytics_collection_queue.csv"


def extract_post_id(url):
    if pd.isna(url):
        return None

    decoded = unquote(str(url))

    group = re.search(r"urn:li:groupPost:(\d+-\d+)", decoded)
    if group:
        return group.group(1)

    match = re.search(
        r"urn:li:(?:share|ugcPost|activity):(\d+)",
        decoded
    )
    if match:
        return match.group(1)

    match = re.search(
        r"(?:share|ugcPost|activity)-(\d+)",
        decoded
    )

    return match.group(1) if match else None


posts = pd.read_csv(SHARES_FILE, dtype=str)
posts["post_id"] = posts["ShareLink"].apply(extract_post_id)

missing = posts[posts["post_id"].isna()]
duplicates = posts[
    posts["post_id"].notna()
    & posts["post_id"].duplicated(keep=False)
]

print("\nSOURCE FILE")
print("-" * 40)
print("CSV records:", len(posts))
print("Unique post IDs:", posts["post_id"].nunique())
print("Missing post IDs:", len(missing))
print("Duplicate post ID rows:", len(duplicates))

if not missing.empty:
    print("\nEXAMPLES OF MISSING IDs:")
    print(missing[["ShareLink", "Date"]].head(10).to_string(index=False))

if not duplicates.empty:
    print("\nEXAMPLES OF DUPLICATE IDs:")
    print(
        duplicates[["post_id", "ShareLink", "Date"]]
        .head(10)
        .to_string(index=False)
    )

print("\nANALYTICS RECORDS")
print("-" * 40)

if PARSED_FILE.exists():
    excel = pd.read_csv(PARSED_FILE, dtype=str)
    excel_ids = set(excel["post_id"].dropna().str.strip())
    excel_ids.discard("")
    print("Parsed Excel records:", len(excel))
    print("Unique Excel post IDs:", len(excel_ids))
    print(
        "Newly collected post present:",
        "7493353546923438080" in excel_ids
    )
else:
    excel_ids = set()
    print("Parsed Excel file not found.")

if HTML_FILE.exists():
    html = pd.read_csv(HTML_FILE, dtype=str)
    html_ids = set(html["post_id"].dropna().str.strip())
    html_ids.discard("")
    print("Unique HTML post IDs:", len(html_ids))
else:
    html_ids = set()
    print("HTML analytics file not found.")

print("\nEXISTING QUEUE")
print("-" * 40)

if QUEUE_FILE.exists():
    queue = pd.read_csv(QUEUE_FILE, dtype=str)
    print("Queue records:", len(queue))
    print(queue["status"].value_counts(dropna=False).to_string())
else:
    print("Queue file not found.")