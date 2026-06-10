from __future__ import annotations

import csv
from pathlib import Path

from data_forge.ingestors.base import Ingestor, Record


class CSVFileIngestor(Ingestor):
    def __init__(
        self,
        file_path: Path,
        body_field: str,
        id_field: str | None = None,
        title_field: str | None = None,
    ) -> None:
        self.file_path = file_path
        self.body_field = body_field
        self.id_field = id_field
        self.title_field = title_field

    def read(self) -> list[Record]:
        records: list[Record] = []
        with open(self.file_path, newline="") as f:
            reader = csv.DictReader(f)
            for i, row in enumerate(reader):
                rid = str(row.get(self.id_field)) if self.id_field else str(i)
                title = str(row.get(self.title_field)) if self.title_field else ""
                body = str(row.get(self.body_field, ""))
                meta = {
                    k: v
                    for k, v in row.items()
                    if k not in (self.id_field, self.title_field, self.body_field)
                }
                records.append(Record(id=rid, title=title, body=body, metadata=meta))
        return records
