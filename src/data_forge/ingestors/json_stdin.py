from __future__ import annotations

import json
import sys

from data_forge.ingestors.base import Ingestor, Record


class JSONStdinIngestor(Ingestor):
    def __init__(
        self,
        body_field: str,
        id_field: str | None = None,
        title_field: str | None = None,
    ) -> None:
        self.body_field = body_field
        self.id_field = id_field
        self.title_field = title_field

    def read(self) -> list[Record]:
        raw = sys.stdin.read()
        data = json.loads(raw)
        if isinstance(data, dict):
            data = [data]
        records: list[Record] = []
        for i, item in enumerate(data):
            rid = str(item.get(self.id_field)) if self.id_field else str(i)
            title = str(item.get(self.title_field)) if self.title_field else ""
            body = str(item.get(self.body_field, ""))
            meta = {
                k: v
                for k, v in item.items()
                if k not in (self.id_field, self.title_field, self.body_field)
            }
            records.append(Record(id=rid, title=title, body=body, metadata=meta))
        return records
