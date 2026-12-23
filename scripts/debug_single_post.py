import requests
from pathlib import Path

POST_URL = (
    "https://www.linkedin.com/feed/update/"
    "urn%3Ali%3AugcPost%3A7325663187012345857"
)

OUTPUT_FILE = Path("data/processed/debug_carousel_20261220.html")

if OUTPUT_FILE.exists():
    raise FileExistsError(
        f"Diagnostic file already exists: {OUTPUT_FILE}"
    )

OUTPUT_FILE.parent.mkdir(parents=True, exist_ok=True)

headers = {
    "User-Agent": (
        "Mozilla/5.0 (Windows NT 10.0; Win64; x64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/120.0.0.0 Safari/537.36"
    )
}

response = requests.get(
    POST_URL,
    headers=headers,
    timeout=20
)

print("HTTP status:", response.status_code)
print("Final URL:", response.url)
print("Content type:", response.headers.get("Content-Type"))

if response.status_code == 200:
    OUTPUT_FILE.write_text(response.text, encoding="utf-8")
    print("Saved to:", OUTPUT_FILE)
    print("HTML size:", len(response.text), "characters")
else:
    print("Request failed. No HTML saved.")