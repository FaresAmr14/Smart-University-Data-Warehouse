import csv
import json

from etl.common.config import DATA_DIR


def read_source_file(source):
    file_path = DATA_DIR / source["file"]

    if not file_path.exists():
        raise FileNotFoundError(
            f"Source file not found: {file_path}"
        )

    if source["format"] == "csv":
        with open(
            file_path,
            "r",
            encoding="utf-8-sig",
            newline=""
        ) as file:
            return list(csv.DictReader(file))

    if source["format"] == "json":
        with open(
            file_path,
            "r",
            encoding="utf-8"
        ) as file:
            records = json.load(file)

        if not isinstance(records, list):
            raise ValueError(
                f"{source['file']} must contain a JSON list."
            )

        return records

    raise ValueError(
        f"Unsupported file format: {source['format']}"
    )
