#!/usr/bin/env python3
"""Veille d'annonces automobiles à partir de flux RSS autorisés.

Les sites ne sont pas explorés directement : ajoutez uniquement des URL de flux
RSS/Atom dont l'utilisation automatisée est permise par leur fournisseur.
"""
from __future__ import annotations

import json
import os
import re
import smtplib
import urllib.request
import xml.etree.ElementTree as ET
from email.message import EmailMessage
from pathlib import Path
from urllib.parse import urlparse

STATE = Path("data/seen.json")
KEYWORDS = re.compile(
    r"\b(voiture|auto|utilitaire|camionnette|fourgon|van|moteur hs|"
    r"moteur cassé|moteur casse|joint de culasse|boîte hs|boite hs|"
    r"boîte de vitesse|boite de vitesse|turbo|injection|accidenté|"
    r"accidente|en panne|à réparer|a reparer|pour pièces|pour pieces)\b",
    re.IGNORECASE,
)
MAX_SEEN = 5000


def text_of(element: ET.Element | None) -> str:
    if element is None:
        return ""
    return " ".join("".join(element.itertext()).split())


def parse_feed(xml_data: bytes, source: str) -> list[dict[str, str]]:
    root = ET.fromstring(xml_data)
    entries = root.findall(".//item")
    if not entries:
        entries = [e for e in root.iter() if e.tag.rsplit("}", 1)[-1] == "entry"]
    results = []
    for item in entries:
        def child(*names: str) -> str:
            for node in item:
                if node.tag.rsplit("}", 1)[-1] in names:
                    if node.tag.rsplit("}", 1)[-1] == "link":
                        return node.attrib.get("href", "") or text_of(node)
                    return text_of(node)
            return ""
        title = child("title")
        description = child("description", "summary", "content")
        link = child("link")
        published = child("pubDate", "published", "updated")
        haystack = f"{title} {description}"
        if not KEYWORDS.search(haystack):
            continue
        if not link or urlparse(link).scheme not in ("http", "https"):
            continue
        results.append({
            "title": title or "Annonce sans titre",
            "description": description[:1200],
            "url": link,
            "published": published,
            "source": source,
        })
    return results


def load_seen() -> set[str]:
    try:
        return set(json.loads(STATE.read_text(encoding="utf-8")))
    except (FileNotFoundError, json.JSONDecodeError):
        return set()


def send_email(items: list[dict[str, str]]) -> None:
    host = os.getenv("SMTP_HOST", "")
    user = os.getenv("SMTP_USER", "")
    password = os.getenv("SMTP_PASSWORD", "")
    recipient = os.getenv("ALERT_EMAIL", "")
    if not all((host, user, password, recipient)):
        print("E-mail non configuré : renseignez les secrets SMTP_* et ALERT_EMAIL.")
        return
    msg = EmailMessage()
    msg["Subject"] = f"Radar Véhicules : {len(items)} nouvelle(s) annonce(s)"
    msg["From"] = user
    msg["To"] = recipient
    lines = ["Nouvelles annonces correspondant aux mots-clés :"]
    for item in items:
        lines += ["", item["title"], item["url"], f"Source : {item['source']}",
                  item["description"]]
    msg.set_content("\n".join(lines))
    port = int(os.getenv("SMTP_PORT", "587"))
    with smtplib.SMTP(host, port, timeout=30) as server:
        server.starttls()
        server.login(user, password)
        server.send_message(msg)


def main() -> None:
    feed_urls = [u.strip() for u in os.getenv("RSS_FEEDS", "").split(",") if u.strip()]
    if not feed_urls:
        print("Aucun flux configuré. Ajoutez des URL RSS/Atom autorisées dans RSS_FEEDS.")
        return
    seen = load_seen()
    fresh: list[dict[str, str]] = []
    for url in feed_urls:
        try:
            request = urllib.request.Request(url, headers={"User-Agent": "RadarVehicules/0.1"})
            with urllib.request.urlopen(request, timeout=25) as response:
                data = response.read(5_000_000)
            for item in parse_feed(data, urlparse(url).netloc):
                key = item["url"]
                if key not in seen:
                    fresh.append(item)
                    seen.add(key)
        except Exception as exc:
            print(f"Flux ignoré ({urlparse(url).netloc}) : {exc}")
    fresh = fresh[:100]
    if fresh:
        print(f"{len(fresh)} nouvelle(s) annonce(s).")
        send_email(fresh)
    else:
        print("Aucune nouvelle annonce correspondante.")
    STATE.parent.mkdir(parents=True, exist_ok=True)
    STATE.write_text(json.dumps(sorted(seen)[-MAX_SEEN:], ensure_ascii=False, indent=2),
                     encoding="utf-8")


if __name__ == "__main__":
    main()
