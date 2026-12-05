import json
from pathlib import Path


SEED_PATH = Path(__file__).resolve().parents[1] / "seed" / "places.json"
CINEMA_SOURCE = "https://kino-best.by/minsk?view=cinemas"


def test_minsk_cinema_catalog_has_multiple_real_venues_without_fake_metadata():
    places = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    cinemas = [place for place in places if place.get("cat") == "Кинотеатры"]

    assert len(cinemas) == 25
    assert len({place["slug"] for place in cinemas}) == len(cinemas)
    assert all(place.get("source") in {"KinoBest", "Hubl"} for place in cinemas)
    assert all(place.get("src") == (CINEMA_SOURCE if place.get("source") == "KinoBest" else "https://hubl.by/minsk/mesta/tip/kinoteatry") for place in cinemas)
    assert all(place.get("rating") == "—" and place.get("reviews") == "—" for place in cinemas)
    assert all((place.get("latitude") is None) == (place.get("longitude") is None) for place in cinemas)
    assert all(place.get("location_verified") is False for place in cinemas)


def test_multi_location_cinema_chains_are_represented_as_separate_branches():
    places = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    cinemas = [place for place in places if place.get("cat") == "Кинотеатры"]
    by_name = {}
    for place in cinemas:
        by_name.setdefault(place["n"], []).append(place)
    by_slug = {place["slug"]: place for place in cinemas}

    assert len(by_name["mooon"]) == 3
    assert len(by_name["АртКинотеатр"]) == 2
    mooon_addresses = {place["addr"] for place in by_name["mooon"]}
    assert mooon_addresses == {
        "ул. Толстого, 1, ТРК Minsk City Mall",
        "ул. Петра Мстиславца, 11, ТРЦ Dana Mall, 3 этаж",
        "ул. Тимирязева, 74А, ТРЦ Palazzo, 3 этаж",
    }
    assert all(place["site"] == "https://mooon.by" for place in by_name["mooon"])
    expected_coordinates = {
        "mooon-minsk-city-mall": (53.889721, 27.545688),
        "mooon-dana-mall": (53.933625, 27.652157),
        "mooon-palazzo": (53.927294, 27.510648),
    }
    for slug, (latitude, longitude) in expected_coordinates.items():
        assert by_slug[slug]["latitude"] == latitude
        assert by_slug[slug]["longitude"] == longitude
        assert by_slug[slug]["location_verified"] is False


def test_new_hubl_venues_are_present_with_unverified_coordinates():
    places = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    by_slug = {place["slug"]: place for place in places}
    expected = {
        "sinemarium-immersive-cinema",
        "skyline-cinema-galileo",
        "prizma-cinema-minsk",
        "3d-cinema-korona-city",
    }
    assert expected <= by_slug.keys()
    for slug in expected:
        place = by_slug[slug]
        assert place["source"] == "Hubl"
        assert place["latitude"] is None
        assert place["longitude"] is None
        assert place["location_verified"] is False
