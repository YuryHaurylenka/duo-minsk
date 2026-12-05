import json
from pathlib import Path


SEED_PATH = Path(__file__).resolve().parents[1] / "seed" / "places.json"
CINEMA_SOURCE = "https://kino-best.by/minsk?view=cinemas"


def test_minsk_cinema_catalog_has_multiple_real_venues_without_fake_metadata():
    places = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    cinemas = [place for place in places if place.get("cat") == "Кинотеатры"]

    assert len(cinemas) == 21
    assert len({place["slug"] for place in cinemas}) == len(cinemas)
    assert all(place.get("source") == "KinoBest" for place in cinemas)
    assert all(place.get("src") == CINEMA_SOURCE for place in cinemas)
    assert all(place.get("rating") == "—" and place.get("reviews") == "—" for place in cinemas)
    assert all(place.get("latitude") is None and place.get("longitude") is None for place in cinemas)
    assert all(place.get("location_verified") is False for place in cinemas)


def test_multi_location_cinema_chains_are_represented_as_separate_branches():
    places = json.loads(SEED_PATH.read_text(encoding="utf-8"))
    cinemas = [place for place in places if place.get("cat") == "Кинотеатры"]
    by_name = {}
    for place in cinemas:
        by_name.setdefault(place["n"], []).append(place)

    assert len(by_name["mooon"]) == 3
    assert len(by_name["АртКинотеатр"]) == 2
