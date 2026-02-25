from dataclasses import dataclass

@dataclass
class DocRecord:
    path: str
    name: str
    ext: str
    size_bytes: int
    mtime: str
    title: str
    text: str
    error: bool