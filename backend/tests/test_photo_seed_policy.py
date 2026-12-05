from app.services.place_seed import PHOTO_FIELDS, photo_seed_values


def test_fully_attributed_https_photo_is_included_in_seed_payload():
    item = {
        "image_url": "https://upload.wikimedia.org/example.jpg",
        "image_source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg",
        "image_author": "Photo Author",
        "image_license": "CC BY-SA 4.0",
        "image_license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    }

    assert photo_seed_values(item) == item


def test_legacy_photo_without_author_and_license_is_ignored():
    item = {
        "image_url": "https://upload.wikimedia.org/example.jpg",
        "image_source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg",
    }

    assert photo_seed_values(item) == {}


def test_missing_photo_metadata_does_not_overwrite_reviewed_database_photo():
    assert photo_seed_values({"n": "Venue without photo metadata"}) == {}


def test_explicit_clear_photo_removes_all_photo_fields():
    assert photo_seed_values({"clear_photo": True}) == {field: None for field in PHOTO_FIELDS}


def test_non_https_photo_sources_are_rejected():
    item = {
        "image_url": "http://images.example.test/photo.jpg",
        "image_source_url": "https://commons.wikimedia.org/wiki/File:Example.jpg",
        "image_author": "Photo Author",
        "image_license": "CC BY-SA 4.0",
        "image_license_url": "https://creativecommons.org/licenses/by-sa/4.0/",
    }

    assert photo_seed_values(item) == {}
