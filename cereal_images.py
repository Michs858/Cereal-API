import unicodedata
from pathlib import Path


IMAGE_DIRECTORY = Path(__file__).parent / "Cereal Pictures" / "Cereal Pictures"
IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png"}


def _normalize_name(name: str) -> str:
    normalized = unicodedata.normalize("NFKC", name).casefold()
    return "".join(character for character in normalized if character.isalnum())


# The supplied image filename spells "Almonds" as "Almons".
IMAGE_NAME_ALIASES = {
    _normalize_name("Muesli Raisins, Dates, & Almonds"): _normalize_name(
        "Muesli Raisins, Dates, & Almons"
    )
}


def _load_image_index(image_directory: Path) -> dict[str, Path]:
    if not image_directory.is_dir():
        raise FileNotFoundError(f"Image directory does not exist: {image_directory}")

    image_index: dict[str, Path] = {}
    for image_path in image_directory.iterdir():
        if not image_path.is_file() or image_path.suffix.casefold() not in IMAGE_EXTENSIONS:
            continue

        normalized_stem = _normalize_name(image_path.stem)
        if normalized_stem in image_index:
            raise RuntimeError(
                f"Multiple image files match the name '{image_path.stem}'."
            )
        image_index[normalized_stem] = image_path

    return image_index


def find_product_image(
    product_name: str,
    image_directory: Path = IMAGE_DIRECTORY,
) -> Path | None:
    normalized_name = _normalize_name(product_name)
    normalized_name = IMAGE_NAME_ALIASES.get(normalized_name, normalized_name)
    return _load_image_index(image_directory.resolve()).get(normalized_name)
