from pathlib import Path
from bs4 import BeautifulSoup

html_file = Path("data/processed/debug_carousel_20261220.html")

html = html_file.read_text(encoding="utf-8")
soup = BeautifulSoup(html, "html.parser")

print("Page title:", soup.title.get_text(strip=True) if soup.title else "Missing")
print("HTML characters:", len(html))

print("\n--- Login indicators ---")
for term in ["Sign in", "Join LinkedIn", "authwall", "checkpoint"]:
    print(f"{term}: {term.lower() in html.lower()}")

print("\n--- Relevant media elements ---")
for selector in [
    "article.main-feed-activity-card",
    "video",
    "[data-vjs-player='true']",
    "ul.feed-images-content",
    "ul.feed-images-content > li",
    "img",
    "button[aria-label]",
]:
    print(f"{selector}: {len(soup.select(selector))}")

print("\n--- Document navigation labels ---")
for button in soup.select("button[aria-label]"):
    label = button.get("aria-label", "")
    if any(word in label.lower() for word in ["page", "document", "next", "previous"]):
        print(label)

print("\n--- Page text preview ---")
print(soup.get_text(" ", strip=True)[:1500])
print("\n--- Image details ---")

for i, img in enumerate(soup.select("article.main-feed-activity-card img"), 1):
    print(f"\nImage {i}")
    print("Alt:", img.get("alt"))
    print("Src:", img.get("src"))
    print("Data-src:", img.get("data-src"))
    print("Class:", img.get("class"))
    print("Parent:", img.parent.name if img.parent else None)
    print("Parent class:", img.parent.get("class") if img.parent else None)
    print("\n--- Media-related elements inside article ---")

article = soup.select_one("article.main-feed-activity-card")

if article:
    for tag in article.find_all(
        ["img", "picture", "source", "iframe", "div", "ul", "li"]
    ):
        attrs = {
            key: value
            for key, value in tag.attrs.items()
            if any(
                term in key.lower()
                for term in ["class", "data", "aria", "role", "src"]
            )
        }

        if (
            tag.name in ["img", "picture", "source", "iframe"]
            or any(
                term in str(attrs).lower()
                for term in ["image", "media", "carousel", "document", "slide"]
            )
        ):
            print(tag.name, attrs)