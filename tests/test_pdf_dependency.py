"""Watchtower regression: require a patched PDF parser and preserve ingestion behavior."""

from pathlib import Path
from importlib.metadata import version

from packaging.version import Version
from pypdf import __version__

from core.agents.lead_architect import LeadArchitect


def test_pdf_dependency_is_patched_and_locked() -> None:
    # 7.4.1 contains the December content-stream allocation fix; use the current
    # released patch pin rather than relying on the old 7.2.0 CMap-only floor.
    assert Version(__version__) >= Version("7.4.1")
    assert version("pypdf") == __version__
    root = Path(__file__).resolve().parents[1]
    for name in ("requirements.txt", "requirements.lock"):
        pins = [
            line for line in (root / name).read_text(encoding="utf-8").splitlines()
            if line.startswith("pypdf==")
        ]
        assert pins == [f"pypdf=={__version__}"]


def _write_two_page_pdf(path: Path) -> None:
    """Build a small, independent PDF fixture, without invoking the PDF library."""
    def stream(text: bytes) -> bytes:
        data = b"BT /F1 12 Tf 10 30 Td (" + text + b") Tj ET\n"
        return b"<< /Length " + str(len(data)).encode("ascii") + b" >>\nstream\n" + data + b"endstream"

    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Count 2 /Kids [3 0 R 4 0 R] >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Resources << /Font << /F1 5 0 R >> >> /Contents 6 0 R >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 300 200] /Resources << /Font << /F1 5 0 R >> >> /Contents 7 0 R >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        stream(b"Synthetic AHU inventory"),
        stream(b"Synthetic installation schedule"),
    ]
    result = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(result))
        result.extend(f"{index} 0 obj\n".encode("ascii") + obj + b"\nendobj\n")
    xref = len(result)
    result.extend(f"xref\n0 {len(offsets)}\n0000000000 65535 f \n".encode("ascii"))
    for offset in offsets[1:]:
        result.extend(f"{offset:010} 00000 n \n".encode("ascii"))
    result.extend(f"trailer\n<< /Size {len(offsets)} /Root 1 0 R >>\nstartxref\n{xref}\n%%EOF\n".encode("ascii"))
    path.write_bytes(bytes(result))


def test_pdf_ingestion_preserves_text_and_provenance(tmp_path: Path) -> None:
    path = tmp_path / "synthetic.pdf"
    _write_two_page_pdf(path)
    result = LeadArchitect()._ingest_project(str(path))
    assert result["project_input_status"] == "available"
    assert result["synthetic"] is False
    assert result["files"] == [{
        "path": str(path),
        "type": "pdf",
        "content": "Synthetic AHU inventory\nSynthetic installation schedule",
    }]


def test_invalid_pdf_is_not_reported_as_ingested(tmp_path: Path) -> None:
    path = tmp_path / "invalid.pdf"
    path.write_bytes(b"not a PDF")
    result = LeadArchitect()._ingest_project(str(path))
    assert result["project_input_status"] == "unavailable"
    assert result["synthetic"] is False
    assert result["files"] == []
