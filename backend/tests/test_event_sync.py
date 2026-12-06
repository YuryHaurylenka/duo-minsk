import json
from types import SimpleNamespace

import pytest

from app.services import event_sync


@pytest.mark.parametrize(
    ("value", "expected"),
    [
        ("https://cdn.example.com/poster.jpg", "https://cdn.example.com/poster.jpg"),
        ("poster.webp", "https://bezkassira.by/events/minsk/poster.webp"),
        ({"url": "https://bezkassira.by/events/minsk/", "contentUrl": "https://cdn.example.com/actual-poster.webp"}, "https://cdn.example.com/actual-poster.webp"),
        ({"url": "https://cdn.example.com/poster.webp"}, "https://cdn.example.com/poster.webp"),
        ({"contentUrl": "/images/poster.jpg"}, "https://bezkassira.by/images/poster.jpg"),
        ([{"thumbnailUrl": "/images/thumb.jpg"}, {"url": "/images/full.jpg"}],
         "https://bezkassira.by/images/thumb.jpg"),
    ],
)
def test_image_url_resolves_json_ld_image_shapes(value, expected):
    assert event_sync._image_url(value, "https://bezkassira.by/events/minsk/") == expected


@pytest.mark.parametrize("value", [None, {}, [], "[object Object]", "javascript:alert(1)", "https://bezkassira.by/events/minsk/?utm_source=duo", "/events/minsk/#details"])
def test_image_url_rejects_invalid_values(value):
    assert event_sync._image_url(value, "https://bezkassira.by/events/minsk/") is None


def test_parse_source_extracts_image_object_url(monkeypatch):
    event = {
        "@type": "Event",
        "name": "Test concert",
        "startDate": "2026-12-10T19:00:00+03:00",
        "url": "/events/test-concert/",
        "image": {"@type": "ImageObject", "url": "/storage/poster.webp"},
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source(
        "bezkassira-concerts",
        "https://bezkassira.by/events/concert-minsk/",
    )

    assert len(parsed) == 1
    assert parsed[0]["image_url"] == "https://bezkassira.by/storage/poster.webp"
    
def test_parse_source_ignores_permanent_listings_with_old_start_dates(monkeypatch):
    event = {
        "@type": "Event",
        "name": "Permanent museum admission",
        "startDate": "2019-11-05T09:00:00+03:00",
        "endDate": "2026-12-31T20:00:00+03:00",
        "url": "/vxodnojbiletvmuzejminiatyurbelarusistranamini-7570/",
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source(
        "bezkassira-culture",
        "https://bezkassira.by/events/culture-minsk/",
    )

    assert parsed == []


def test_parse_source_classifies_structured_movie_screenings(monkeypatch):
    event = {
        "@type": "ScreeningEvent",
        "name": "A winter film",
        "startDate": "2026-12-10T19:00:00+03:00",
        "screeningOf": {"@type": "Movie", "name": "A winter film"},
        "location": {
            "@type": "MovieTheater",
            "name": "Silver Screen в ТРЦ Arena City",
            "address": {"streetAddress": "пр-т Победителей, 84", "addressLocality": "Минск"},
        },
        "offers": {"url": "https://tickets.example/screening/1", "price": "14"},
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source(
        "hubl-cinema",
        "https://hubl.by/minsk/kino",
    )

    assert len(parsed) == 1
    assert parsed[0]["category"] == "Кино"
    assert parsed[0]["venue"] == "Silver Screen в ТРЦ Arena City"
    assert parsed[0]["address"] == "пр-т Победителей, 84, Минск"
    assert parsed[0]["ticket_url"] == "https://tickets.example/screening/1"


def test_sync_events_reports_empty_hubl_screening_feed(monkeypatch):
    class FakeSession:
        def __init__(self):
            self.committed = False

        def execute(self, statement):
            raise AssertionError("No rows should be upserted for an empty source")

        def commit(self):
            self.committed = True

    session = FakeSession()
    monkeypatch.setattr(
        event_sync,
        "SOURCES",
        {"hubl-cinema": ("Hubl cinema", "https://hubl.by/minsk/kino", "minsk")},
    )
    monkeypatch.setattr(event_sync, "_parse_source", lambda *args: [])

    result = event_sync.sync_events(session)

    assert result["upserted"] == 0
    assert result["failures"] == [{
        "source": "hubl-cinema",
        "error": "No structured cinema screenings found; verify the live Hubl page format and parser.",
    }]
    assert session.committed is True


def test_parse_event_datetime_treats_naive_values_as_minsk_local_time():
    parsed = event_sync._parse_event_datetime("2026-12-10T19:00:00")
    assert parsed is not None
    assert parsed.isoformat() == "2026-12-10T19:00:00+03:00"


def test_parse_event_datetime_preserves_explicit_utc_offset():
    parsed = event_sync._parse_event_datetime("2026-12-10T16:00:00Z")
    assert parsed is not None
    assert parsed.isoformat() == "2026-12-10T16:00:00+00:00"


def test_parse_event_datetime_rejects_invalid_values():
    assert event_sync._parse_event_datetime("not-a-date") is None
    assert event_sync._parse_event_datetime(None) is None


def test_parse_source_uses_minsk_timezone_for_naive_screening_times(monkeypatch):
    event = {
        "@type": "ScreeningEvent",
        "name": "Local time screening",
        "startDate": "2026-12-10T19:30:00",
        "endDate": "2026-12-10T21:00:00",
        "screeningOf": {"@type": "Movie", "name": "Local time screening"},
        "location": {"@type": "MovieTheater", "name": "mooon Dana Mall"},
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)
    parsed = event_sync._parse_source("hubl-cinema", "https://hubl.by/minsk/kino")
    assert len(parsed) == 1
    assert parsed[0]["starts_at"].isoformat() == "2026-12-10T19:30:00+03:00"
    assert parsed[0]["ends_at"].isoformat() == "2026-12-10T21:00:00+03:00"


def test_parse_source_finds_screening_event_inside_json_ld_graph(monkeypatch):
    event = {
        "@type": ["Event", "ScreeningEvent"],
        "name": "Graph screening",
        "startDate": "2026-12-10T19:00:00+03:00",
        "screeningOf": {"@type": "Movie", "name": "Graph screening"},
        "location": {"@type": "MovieTheater", "name": "mooon Palazzo"},
    }
    payload = {"@context": "https://schema.org", "@graph": [{"@type": "WebPage"}, event]}
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(payload)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source("hubl-cinema", "https://hubl.by/minsk/kino")

    assert len(parsed) == 1
    assert parsed[0]["title"] == "Graph screening"
    assert parsed[0]["venue"] == "mooon Palazzo"
    assert parsed[0]["category"] == "Кино"


def test_parse_source_skips_screenings_with_invalid_start_dates(monkeypatch):
    event = {
        "@type": "ScreeningEvent",
        "name": "Broken date screening",
        "startDate": "tomorrow at seven",
        "screeningOf": {"@type": "Movie", "name": "Broken date screening"},
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    assert event_sync._parse_source("hubl-cinema", "https://hubl.by/minsk/kino") == []


@pytest.mark.parametrize(
    "event_type",
    [
        "https://schema.org/ScreeningEvent",
        "http://schema.org/ScreeningEvent",
        "schema:ScreeningEvent",
        ["https://schema.org/Event", "https://schema.org/ScreeningEvent"],
    ],
)
def test_walk_events_accepts_absolute_and_namespaced_schema_types(event_type):
    event = {"@type": event_type, "name": "Schema URI screening"}
    assert list(event_sync._walk_events({"@graph": [event]})) == [event]


def test_parse_source_reads_aggregate_offer_price_range_and_currency(monkeypatch):
    event = {
        "@type": "ScreeningEvent",
        "name": "Aggregate offer screening",
        "startDate": "2026-12-10T19:00:00+03:00",
        "offers": {
            "@type": "AggregateOffer",
            "lowPrice": "10.00",
            "highPrice": "42.00",
            "priceCurrency": "BYN",
            "url": "https://hubl.by/go/123",
        },
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source("hubl-cinema", "https://hubl.by/minsk/kino")

    assert len(parsed) == 1
    assert parsed[0]["price_min"] == 10.0
    assert parsed[0]["price_max"] == 42.0
    assert parsed[0]["currency"] == "BYN"
    assert parsed[0]["ticket_url"] == "https://hubl.by/go/123"


def test_parse_source_does_not_duplicate_city_in_street_address(monkeypatch):
    event = {
        "@type": "ScreeningEvent",
        "name": "Address normalization screening",
        "startDate": "2026-12-10T19:00:00+03:00",
        "location": {
            "name": "Кинотеатр Мир",
            "address": {
                "streetAddress": "ул. Козлова, 4А, Минск, Минская область",
                "addressLocality": "Минск",
            },
        },
        "offers": {"price": "12.00", "priceCurrency": "BYN"},
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source("hubl-cinema", "https://hubl.by/minsk/kino")

    assert parsed[0]["address"] == "ул. Козлова, 4А, Минск, Минская область"
    assert parsed[0]["price_min"] == parsed[0]["price_max"] == 12.0


def test_parse_source_collapses_repeated_whitespace_in_addresses(monkeypatch):
    event = {
        "@type": "ScreeningEvent",
        "name": "Whitespace normalization screening",
        "startDate": "2026-12-10T19:00:00+03:00",
        "location": {
            "name": "Кинотеатр Мир",
            "address": {
                "streetAddress": "ул.   Козлова,    4А",
                "addressLocality": "Минск",
            },
        },
    }
    response = SimpleNamespace(
        text=f'<script type="application/ld+json">{json.dumps(event)}</script>',
        raise_for_status=lambda: None,
    )
    monkeypatch.setattr(event_sync.requests, "get", lambda *args, **kwargs: response)

    parsed = event_sync._parse_source("hubl-cinema", "https://hubl.by/minsk/kino")

    assert parsed[0]["address"] == "ул. Козлова, 4А, Минск"
