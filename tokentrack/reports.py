from __future__ import annotations

from datetime import date
from typing import Any

from .analytics import breakdown

PAGE_W, PAGE_H = 595, 842


def _clip(text: Any, length: int) -> str:
    value = str(text).encode("latin-1", "replace").decode("latin-1")
    return value if len(value) <= length else value[: length - 1] + "."


class _Pdf:
    """Tiny dependency-free PDF writer: Helvetica text, lines, and boxes."""

    def __init__(self) -> None:
        self.parts: list[str] = []
        self.y = PAGE_H - 50

    def text(
        self,
        value: Any,
        x: float = 50,
        y: float | None = None,
        size: float = 10,
        bold: bool = False,
        color: tuple[float, float, float] = (0, 0, 0),
    ) -> None:
        y = self.y if y is None else y
        text = str(value).encode("latin-1", "replace").decode("latin-1")
        escaped = text.replace("\\", "\\\\").replace("(", "\\(").replace(")", "\\)")
        font = "F2" if bold else "F1"
        r, g, b = color
        self.parts.append(
            f"BT /{font} {size} Tf {r:.3f} {g:.3f} {b:.3f} rg "
            f"1 0 0 1 {x:.1f} {y:.1f} Tm ({escaped}) Tj ET\n"
        )

    def right(self, value: Any, right_x: float, y: float | None = None, **kwargs: Any) -> None:
        size = float(kwargs.get("size", 10))
        width = len(str(value)) * size * 0.52
        self.text(value, right_x - width, y, **kwargs)

    def line(self, x1: float, y1: float, x2: float, y2: float, color: tuple[float, float, float]) -> None:
        r, g, b = color
        self.parts.append(f"0.7 w {r:.3f} {g:.3f} {b:.3f} RG {x1:.1f} {y1:.1f} m {x2:.1f} {y2:.1f} l S\n")

    def rect(self, x: float, y: float, w: float, h: float, color: tuple[float, float, float]) -> None:
        r, g, b = color
        self.parts.append(f"{r:.3f} {g:.3f} {b:.3f} rg {x:.1f} {y:.1f} {w:.1f} {h:.1f} re f\n")

    def down(self, amount: float) -> None:
        self.y -= amount


def _assemble(pdf: _Pdf) -> bytes:
    content = "".join(pdf.parts).encode("latin-1")
    objects = [
        b"<< /Type /Catalog /Pages 2 0 R >>",
        b"<< /Type /Pages /Kids [3 0 R] /Count 1 >>",
        b"<< /Type /Page /Parent 2 0 R /MediaBox [0 0 595 842] "
        b"/Resources << /Font << /F1 5 0 R /F2 6 0 R >> >> /Contents 4 0 R >>",
        b"<< /Length " + str(len(content)).encode() + b" >>\nstream\n" + content + b"endstream",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>",
        b"<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica-Bold >>",
    ]
    out = bytearray(b"%PDF-1.4\n")
    offsets = [0]
    for index, obj in enumerate(objects, 1):
        offsets.append(len(out))
        out += f"{index} 0 obj\n".encode() + obj + b"\nendobj\n"
    xref = len(out)
    out += f"xref\n0 {len(objects) + 1}\n".encode()
    out += b"0000000000 65535 f \n"
    for offset in offsets[1:]:
        out += f"{offset:010d} 00000 n \n".encode()
    out += (
        f"trailer\n<< /Size {len(objects) + 1} /Root 1 0 R >>\n"
        f"startxref\n{xref}\n%%EOF\n"
    ).encode()
    return bytes(out)


def build_report_pdf(
    rows: list[dict[str, Any]],
    stats: dict[str, Any],
    *,
    full: bool = False,
    days: int = 30,
) -> bytes:
    pdf = _Pdf()
    muted = (0.55, 0.62, 0.70)
    bright = (0.90, 0.95, 0.98)
    accent = (0.37, 0.92, 0.83)

    pdf.rect(0, PAGE_H - 92, PAGE_W, 92, (0.05, 0.08, 0.11))
    pdf.text("TokenLedger Report", 50, PAGE_H - 38, 20, True, accent)
    pdf.text(
        f"Last {days} days | generated {date.today().isoformat()} | "
        + ("PRO REPORT" if full else "FREE PREVIEW"),
        50,
        PAGE_H - 62,
        9,
        False,
        (0.65, 0.72, 0.78),
    )
    pdf.y = PAGE_H - 120

    cards = [
        ("SPEND", f"${stats['cost']:.4f}"),
        ("REQUESTS", str(stats["requests"])),
        ("TOKENS", f"{stats['total_tokens']:,}"),
        ("CACHE HIT", f"{stats['cache_hit_rate']}%"),
    ]
    x = 50.0
    for label, value in cards:
        pdf.rect(x, pdf.y - 50, 118, 50, (0.08, 0.11, 0.15))
        pdf.text(label, x + 10, pdf.y - 16, 8, False, muted)
        pdf.text(value, x + 10, pdf.y - 38, 13, True, bright)
        x += 124
    pdf.down(78)

    limit = 14 if full else 5
    for title, field, cost_col, count_col in (
        ("By model", "model", 330, 420),
        ("By project", "project", 330, 420),
    ):
        groups = breakdown(rows, field)
        pdf.text(title, 50, pdf.y, 12, True, bright)
        pdf.down(6)
        pdf.line(50, pdf.y, 545, pdf.y, (0.20, 0.28, 0.35))
        pdf.down(14)
        pdf.text("NAME", 50, pdf.y, 8, False, muted)
        pdf.right("COST", cost_col, pdf.y, size=8, color=muted)
        pdf.right("CALLS", count_col, pdf.y, size=8, color=muted)
        pdf.down(14)
        for item in groups[:limit]:
            pdf.text(_clip(item["name"], 38), 50, pdf.y, 9, color=bright)
            pdf.right(f"${item['cost']:.4f}", cost_col, pdf.y, size=9, color=bright)
            pdf.right(str(item["requests"]), count_col, pdf.y, size=9, color=bright)
            pdf.down(13)
        if not full and len(groups) > limit:
            pdf.text("+ more rows in Pro", 50, pdf.y, 8, False, accent)
            pdf.down(13)
        pdf.down(12)

    pdf.text("Recent activity", 50, pdf.y, 12, True, bright)
    pdf.down(6)
    pdf.line(50, pdf.y, 545, pdf.y, (0.20, 0.28, 0.35))
    pdf.down(14)
    pdf.text("WHEN", 50, pdf.y, 8, False, muted)
    pdf.text("MODEL", 210, pdf.y, 8, False, muted)
    pdf.right("COST", 545, pdf.y, size=8, color=muted)
    pdf.down(14)
    for row in rows[:limit]:
        pdf.text(str(row["ts"])[:19].replace("T", " "), 50, pdf.y, 8, color=bright)
        pdf.text(_clip(row["model"], 30), 210, pdf.y, 8, color=bright)
        pdf.right(f"${float(row['cost']):.5f}", 545, pdf.y, size=8, color=bright)
        pdf.down(12)

    if not full:
        pdf.rect(0, 90, PAGE_W, 34, (0.12, 0.09, 0.06))
        pdf.text("FREE PREVIEW — upgrade to Pro for the full report", 50, 102, 10, True, (1.0, 0.75, 0.45))

    pdf.line(50, 62, 545, 62, (0.20, 0.28, 0.35))
    pdf.text("Estimates based on editable pricing rates. Not an invoice.", 50, 46, 8, False, muted)
    pdf.text("tokenledger · local-first", 420, 46, 8, False, muted)
    return _assemble(pdf)
