"""
Document loader supporting PDF, Markdown, Plain Text, CSV, and JSON documents.
Preserves metadata (source name, file type, file size, timestamps, headers).
"""

import os
import json
import csv
from pathlib import Path
from dataclasses import dataclass, field
from typing import List, Dict, Any, Optional
import pypdf


@dataclass
class Document:
    doc_id: str
    title: str
    content: str
    file_path: str
    file_type: str
    metadata: Dict[str, Any] = field(default_factory=dict)


class DocumentLoader:
    """Loads documents from various file formats and directories."""

    SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".csv", ".json"}

    @classmethod
    def load_file(cls, file_path: str | Path) -> Document:
        path = Path(file_path).resolve()
        if not path.exists():
            raise FileNotFoundError(f"Source file not found: {path}")

        ext = path.suffix.lower()
        title = path.stem.replace("_", " ").replace("-", " ").title()
        doc_id = path.name

        base_metadata = {
            "filename": path.name,
            "path": str(path),
            "size_bytes": path.stat().st_size,
            "extension": ext
        }

        if ext == ".txt":
            content = cls._load_txt(path)
        elif ext == ".md":
            content = cls._load_markdown(path)
        elif ext == ".pdf":
            content = cls._load_pdf(path)
        elif ext == ".csv":
            content = cls._load_csv(path)
        elif ext == ".json":
            content = cls._load_json(path)
        else:
            raise ValueError(f"Unsupported file extension '{ext}'. Supported: {cls.SUPPORTED_EXTENSIONS}")

        return Document(
            doc_id=doc_id,
            title=title,
            content=content.strip(),
            file_path=str(path),
            file_type=ext.lstrip("."),
            metadata=base_metadata
        )

    @classmethod
    def load_directory(cls, dir_path: str | Path, recursive: bool = True) -> List[Document]:
        folder = Path(dir_path).resolve()
        if not folder.exists() or not folder.is_dir():
            raise NotADirectoryError(f"Directory not found: {folder}")

        docs = []
        pattern = "**/*" if recursive else "*"
        for p in folder.glob(pattern):
            if p.is_file() and p.suffix.lower() in cls.SUPPORTED_EXTENSIONS:
                try:
                    docs.append(cls.load_file(p))
                except Exception as e:
                    print(f"[Warning] Failed to load {p.name}: {e}")
        return docs

    @staticmethod
    def _load_txt(path: Path) -> str:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    def _load_markdown(path: Path) -> str:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            return f.read()

    @staticmethod
    def _load_pdf(path: Path) -> str:
        reader = pypdf.PdfReader(str(path))
        pages_text = []
        for i, page in enumerate(reader.pages):
            page_text = page.extract_text() or ""
            if page_text.strip():
                pages_text.append(f"[Page {i+1}]\n{page_text.strip()}")
        return "\n\n".join(pages_text)

    @staticmethod
    def _load_csv(path: Path) -> str:
        rows = []
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            reader = csv.reader(f)
            headers = next(reader, None)
            if headers:
                rows.append(" | ".join(headers))
                rows.append("-" * 40)
            for row in reader:
                if any(cell.strip() for cell in row):
                    rows.append(" | ".join(row))
        return "\n".join(rows)

    @staticmethod
    def _load_json(path: Path) -> str:
        with open(path, "r", encoding="utf-8", errors="replace") as f:
            data = json.load(f)
        if isinstance(data, list):
            return "\n\n".join([json.dumps(item, indent=2) for item in data])
        return json.dumps(data, indent=2)
