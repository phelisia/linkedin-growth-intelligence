import json
from pathlib import Path
from bs4 import BeautifulSoup

html_path = Path("data/processed/debug_carousel_20261220.html")

html = html_path.read_text(encoding="utf-8")
soup = BeautifulSoup(html, "html.parser")

iframe = soup.select_one(
    "iframe[data-id='feed-paginated-document-content']"
)

if iframe is None:
    print("No native document iframe found.")
else:
    config_text = iframe.get("data-native-document-config")

    try:
        config = json.loads(config_text)

        doc = config.get("doc", {})
        page_count = doc.get("totalPageCount")
        doc_type = doc.get("type")

        print("Document detected: True")
        print("Document type:", doc_type)
        print("Page count:", page_count)
        print("Cover pages:", len(doc.get("coverPages", [])))

        if doc_type == "presentation" and isinstance(page_count, int):
            print("Proposed raw classification:",
                  "multi_image" if page_count > 1 else "single_image")

    except (json.JSONDecodeError, TypeError):
        print("Document configuration could not be parsed.")