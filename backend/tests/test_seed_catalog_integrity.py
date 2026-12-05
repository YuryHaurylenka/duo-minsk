import json
from pathlib import Path

from app.services.place_seed import photo_seed_values


SEED_PATH = Path(__file__).resolve().parents[1] / "seed" / "places.json"


def load_places():
    return json.loads(SEED_PATH.read_text(encoding="utf-8"))


def test_catalog_slugs_are_unique_and_stable():
    places = load_places()
    slugs = [place.get("slug") for place in places]

    assert all(isinstance(slug, str) and slug.strip() for slug in slugs)
    assert len(slugs) == len(set(slugs))


def test_verified_locations_always_have_valid_minsk_coordinates():
    for place in load_places():
        latitude = place.get("latitude")
        longitude = place.get("longitude")

        if place.get("location_verified") is True:
            assert isinstance(latitude, (int, float)), place["slug"]
            assert isinstance(longitude, (int, float)), place["slug"]
            assert 53.7 <= latitude <= 54.1, place["slug"]
            assert 27.2 <= longitude <= 27.9, place["slug"]


def test_catalog_risk_and_difficulty_values_match_supported_contract():
    for place in load_places():
        assert place.get("risk") in {"good", "caution", "avoid"}, place["slug"]
        assert place.get("level") in {1, 2, 3, 4, 5}, place["slug"]


def test_incompletely_attributed_seed_photos_are_never_imported():
    attribution_fields = ("image_source_url", "image_author", "image_license", "image_license_url")
    for place in load_places():
        if place.get("image_url") and not all(
            isinstance(place.get(field), str) and place[field].strip()
            for field in attribution_fields
        ):
            assert photo_seed_values(place) == {}, place["slug"]
