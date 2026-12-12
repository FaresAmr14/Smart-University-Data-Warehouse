import hashlib
import json


def generate_row_hash(record):
    record_json = json.dumps(
        record,
        sort_keys=True,
        ensure_ascii=False
    )

    return hashlib.sha256(
        record_json.encode("utf-8")
    ).digest()
