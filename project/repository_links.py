"""Add canonical GitHub links and the pinned detector revision to report styles."""

import json
from pathlib import Path

from bs4 import BeautifulSoup


def add_repository_links(html_text):
    metadata_path = Path(__file__).resolve().parent / "repository.json"
    if not metadata_path.exists():
        return html_text
    metadata = json.loads(metadata_path.read_text())
    soup = BeautifulSoup(html_text, "html.parser")
    url = metadata["url"]
    cover = soup.select_one(".cover-bottom")
    if cover is not None:
        cover.append(soup.new_tag("br"))
        link = soup.new_tag("a", href=url)
        link.string = url
        cover.append(link)
    intro = soup.find("section", id="introduction") or soup.find("section", id="intro")
    if intro is not None:
        note = soup.new_tag("p", attrs={"class": "note repository-info"})
        note.append("Repository และคู่มือ: ")
        readme = soup.new_tag("a", href=metadata["project_url"])
        readme.string = "GitHub — โครงงานนับผลมะนาว"
        note.append(readme)
        if metadata.get("source_revision"):
            note.append(" · ซอร์สโค้ดที่ใช้อ้างอิง: ")
            source = soup.new_tag("a", href=metadata["source_url"])
            source.string = metadata["source_revision"][:12]
            note.append(source)
        intro.append(note)
    return str(soup)
