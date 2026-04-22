"""
Document loader for the veterinary clinic RAG system.

Reads all .txt files from a given directory and returns them as
LangChain Document objects with metadata (source filename, timestamp).
"""

from __future__ import annotations

import os
from datetime import datetime, timezone
from typing import List

from langchain_core.documents import Document


def load_documents_from_directory(directory: str) -> List[Document]:
    """
    Load every *.txt file inside *directory* and return a list of
    LangChain ``Document`` objects.

    Each document carries the following metadata:
    - ``source``          – absolute path of the originating file
    - ``filename``        – base filename (e.g. ``servicios.txt``)
    - ``loaded_at``       – ISO-8601 UTC timestamp of when the file was read

    Parameters
    ----------
    directory : str
        Path to the folder that contains the ``.txt`` knowledge-base files.

    Returns
    -------
    List[Document]
        A (possibly empty) list of ``Document`` instances.
    """
    documents: List[Document] = []

    if not os.path.isdir(directory):
        print(f"[DocumentLoader] El directorio no existe: {directory}")
        return documents

    loaded_at = datetime.now(timezone.utc).isoformat()

    for filename in sorted(os.listdir(directory)):
        if not filename.lower().endswith(".txt"):
            continue

        filepath = os.path.join(directory, filename)
        if not os.path.isfile(filepath):
            continue

        try:
            with open(filepath, "r", encoding="utf-8") as fh:
                content = fh.read().strip()
        except Exception as exc:
            print(f"[DocumentLoader] Error al leer {filepath}: {exc}")
            continue

        if not content:
            print(f"[DocumentLoader] Archivo vacío, se omite: {filepath}")
            continue

        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source": filepath,
                    "filename": filename,
                    "loaded_at": loaded_at,
                },
            )
        )

    print(
        f"[DocumentLoader] Se cargaron {len(documents)} documento(s) "
        f"desde {directory}"
    )
    return documents
