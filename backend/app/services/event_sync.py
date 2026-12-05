"""Structured-data event importer. Sources are intentionally allow-listed."""
from datetime import datetime, timezone
import json
import re
from uuid import uuid4
from urllib.parse import urljoin, urlparse
from zoneinfo import ZoneInfo
import requests
from bs4 import BeautifulSoup
from sqlalchemy.dialects.postgresql import insert
from app.models.entities import DuoEvent

MINSK_TZ = ZoneInfo("Europe/Minsk")


SOURCES = {
    "hubl-minsk": ("Hubl Minsk", "https://hubl.by/minsk/afisha", "minsk"),
    "hubl-cinema": ("Hubl — киноафиша Минска", "https://hubl.by/minsk/kino", "minsk"),
    "bezkassira-concerts": ("BezKassira — концерты", "https://bezkassira.by/events/concert-minsk/", "minsk"),
    "bezkassira-culture": ("BezKassira — культура", "https://bezkassira.by/events/culture-minsk/", "minsk"),
}


def _is_event_type(value):
    """Match compact, namespaced, and absolute Schema.org event type names."""
    values = value if isinstance(value, list) else [value]
    for item in values:
        if not isinstance(item, str):
            continue
        normalized = item.rstrip("/").rsplit("/", 1)[-1].rsplit(":", 1)[-1]
        if normalized in {"Event", "ScreeningEvent"}:
            return True
    return False


def _walk_events(node):
    if isinstance(node, dict):
        if _is_event_type(node.get("@type")):
            yield node
        for value in node.values():
            yield from _walk_events(value)
    elif isinstance(node, list):
        for value in node:
            yield from _walk_events(value)


def _image_url(value, base_url):
    """Resolve JSON-LD image values to a safe absolute HTTP(S) URL."""
    if isinstance(value, list):
        for item in value:
            resolved = _image_url(item, base_url)
            if resolved:
                return resolved
        return None
    if isinstance(value, dict):
        for key in ("contentUrl", "thumbnailUrl", "url", "@id"):
            resolved = _image_url(value.get(key), base_url)
            if resolved:
                return resolved
        return None
    if not isinstance(value, str):
        return None
    candidate = value.strip()
    if not candidate or candidate.lower() == "[object object]":
        return None
    resolved = urljoin(base_url, candidate)
    parsed = urlparse(resolved)
    base = urlparse(base_url)
    same_page = (
        parsed.scheme.lower() == base.scheme.lower()
        and parsed.netloc.lower() == base.netloc.lower()
        and parsed.path.rstrip("/") == base.path.rstrip("/")
    )
    if same_page:
        return None
    return resolved if parsed.scheme in {"http", "https"} and parsed.netloc else None


def _text(value):
    if isinstance(value, dict):
        return value.get("name") or value.get("@id") or ""
    return str(value or "")



def _parse_event_datetime(value):
    """Parse source timestamps; naive Hubl dates are local Minsk wall time."""
    if value in (None, ""):
        return None
    try:
        parsed = datetime.fromisoformat(str(value).replace("Z", "+00:00"))
    except (TypeError, ValueError):
        return None
    if parsed.tzinfo is None:
        parsed = parsed.replace(tzinfo=MINSK_TZ)
    return parsed


def _parse_source(key, url, city_slug="minsk"):
    response = requests.get(url, timeout=20, headers={"User-Agent": "DUO event indexer/1.0"})
    response.raise_for_status()
    soup = BeautifulSoup(response.text, "html.parser")
    items = []
    for script in soup.select('script[type="application/ld+json"]'):
        try:
            payload = json.loads(script.string or script.get_text())
        except (ValueError, TypeError):
            continue
        for event in _walk_events(payload):
            title, start = _text(event.get("name")), event.get("startDate")
            if not title or not start:
                continue
            starts_at = _parse_event_datetime(start)
            if starts_at is None:
                continue
            ends_at = _parse_event_datetime(event.get("endDate"))
            # Some source pages expose permanent attractions as multi-year "events".
            if (datetime.now(timezone.utc) - starts_at.astimezone(timezone.utc)).days > 365:
                continue
            location = event.get("location") or {}
            address = location.get("address") or {}
            if isinstance(address, dict):
                street = re.sub(r"\\s+", " ", str(address.get("streetAddress") or "")).strip(" ,")
                locality = re.sub(r"\\s+", " ", str(address.get("addressLocality") or "")).strip(" ,")
                address = ", ".join(filter(None, [street, locality if locality and locality.casefold() not in street.casefold() else None]))
            offers = event.get("offers") or {}
            if isinstance(offers, list):
                offers = offers[0] if offers else {}
            price_min = offers.get("lowPrice", offers.get("price")) if isinstance(offers, dict) else None
            price_max = offers.get("highPrice", offers.get("price")) if isinstance(offers, dict) else None

            def parse_price(value):
                try:
                    parsed = float(re.sub(r"[^0-9.]", "", str(value))) if value not in (None, "") else None
                    return parsed if parsed is not None and parsed >= 0 else None
                except (TypeError, ValueError):
                    return None

            price_min, price_max = parse_price(price_min), parse_price(price_max)
            event_url = urljoin(
                url,
                event.get("url")
                or (offers.get("url") if isinstance(offers, dict) else "")
                or "#"+re.sub(r"[^a-z0-9]+", "-", title.lower())+"-"+str(start),
            )
            venue = _text(location.get("name"))
            event_type = _text(event.get("eventType"))
            is_movie = key == "hubl-cinema" or bool(event.get("screeningOf") or event.get("workPresented")) or bool(
                re.search(r"кино|фильм|cinema", " ".join((event_type, title, venue)), re.IGNORECASE)
            )
            items.append({
                "city_slug": city_slug,
                "source_key": key, "source_url": event_url, "title": title[:500],
                "description": BeautifulSoup(str(event.get("description") or ""), "html.parser").get_text(" ", strip=True)[:4000],
                "category": "Кино" if is_movie else (event_type or "Событие"), "venue": venue,
                "address": str(address)[:500], "starts_at": starts_at, "ends_at": ends_at,
                "price_min": price_min, "price_max": price_max, "currency": (offers.get("priceCurrency") if isinstance(offers, dict) else None) or "BYN",
                "image_url": _image_url(event.get("image"), event_url),
                "ticket_url": urljoin(event_url, str(offers.get("url"))) if isinstance(offers, dict) and offers.get("url") else None,
                "status": "scheduled", "last_verified_at": datetime.now(timezone.utc),
            })
    return items


def sync_events(db):
    total, failures = 0, []
    for key, (_, url, city_slug) in SOURCES.items():
        try:
            items = _parse_source(key, url, city_slug)
            if key == "hubl-cinema" and not items:
                failures.append({
                    "source": key,
                    "error": "No structured cinema screenings found; verify the live Hubl page format and parser.",
                })
                continue
            for item in items:
                stmt = insert(DuoEvent).values(id=uuid4(), **item, created_at=datetime.now(timezone.utc), updated_at=datetime.now(timezone.utc)).on_conflict_do_update(
                    constraint="duo_events_source_key_source_url_key",
                    set_={**item, "updated_at": datetime.now(timezone.utc)},
                )
                db.execute(stmt)
            total += len(items)
        except Exception as exc:
            failures.append({"source": key, "error": str(exc)[:300]})
    db.commit()
    return {"upserted": total, "failures": failures, "checked_at": datetime.now(timezone.utc).isoformat()}
