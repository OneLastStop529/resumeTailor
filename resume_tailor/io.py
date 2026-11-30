"""Bounded, strict JSON and private local output."""
import json
import os
import unicodedata
from pathlib import Path


def no_duplicates(pairs):
    result = {}
    for key, value in pairs:
        if key in result:
            raise ValueError("Duplicate JSON key")
        result[key] = value
    return result


def parse(text):
    if len(text.encode("utf-8")) > 1_000_000:
        raise ValueError("JSON exceeds 1 MB limit")
    data = json.loads(text, object_pairs_hook=no_duplicates,
                      parse_constant=lambda _: (_ for _ in ()).throw(ValueError("Invalid JSON number")))

    def inspect(item):
        if isinstance(item, str) and any(unicodedata.category(c) in ("Cc", "Cs", "Cf") for c in item):
            raise ValueError("Control, surrogate and invisible format characters are not allowed")
        if isinstance(item, dict):
            for key, value in item.items():
                inspect(key)
                inspect(value)
        elif isinstance(item, list):
            for value in item:
                inspect(value)
    inspect(data)
    return data


def read(path, model=None):
    with Path(path).open("r", encoding="utf-8") as stream:
        text = stream.read(1_000_001)
    data = parse(text)
    return model.model_validate(data) if model else data


def write(path, data):
    path = Path(path)
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    # Exclusive creation prevents overwriting inputs or following existing symlinks.
    fd = os.open(path, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600)
    with os.fdopen(fd, "w", encoding="utf-8") as stream:
        if hasattr(data, "model_dump"):
            data = data.model_dump(mode="json")
        json.dump(data, stream, ensure_ascii=False, indent=2)
        stream.write("\n")
