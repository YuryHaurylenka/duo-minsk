from urllib.parse import urlparse

PHOTO_FIELDS = (
    "image_url",
    "image_source_url",
    "image_author",
    "image_license",
    "image_license_url",
)


def _is_https_url(value: object) -> bool:
    if not isinstance(value, str) or not value.strip():
        return False
    parsed = urlparse(value.strip())
    return parsed.scheme == "https" and bool(parsed.netloc)


def photo_seed_values(item: dict) -> dict:
    """Return only fully attributed HTTPS photo fields for a catalog seed.

    Legacy image URLs without creator/license metadata are intentionally ignored.
    Omitting photo fields preserves an already-reviewed database photo on upsert.
    Set clear_photo=true to explicitly remove a photo and its attribution.
    """
    if item.get("clear_photo") is True:
        return {field: None for field in PHOTO_FIELDS}

    if not all(isinstance(item.get(field), str) and item[field].strip() for field in PHOTO_FIELDS):
        return {}

    url_fields = ("image_url", "image_source_url", "image_license_url")
    if not all(_is_https_url(item[field]) for field in url_fields):
        return {}

    return {field: item[field].strip() for field in PHOTO_FIELDS}
