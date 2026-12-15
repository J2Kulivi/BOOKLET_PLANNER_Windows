from dataclasses import dataclass
from typing import Iterable, List, Optional, Union

PageToken = Union[int, str]


@dataclass(frozen=True)
class SheetImposition:
    sheet: int
    front: tuple[PageToken, PageToken]
    back: tuple[PageToken, PageToken]
    creep_mm: float = 0.0


def _normalize_manual_positions(
    page_count: int,
    blank_positions: Optional[Iterable[int]],
) -> List[int]:
    if blank_positions is None:
        return []
    positions = sorted({int(p) for p in blank_positions})
    max_allowed = page_count + len(positions) + 4
    if any(p < 1 or p > max_allowed for p in positions):
        raise ValueError("Uma posição manual está fora do intervalo permitido.")
    return positions


def impose_saddle_stitch(
    page_count: int,
    blank_positions: Optional[Iterable[int]] = None,
    paper_thickness_mm: float = 0.10,
    flip_mode: str = "long_edge",
    cover_lock: bool = True,
) -> dict:
    if not isinstance(page_count, int) or page_count < 1:
        raise ValueError("O número de páginas deve ser maior que zero.")
    if paper_thickness_mm < 0:
        raise ValueError("A espessura do papel não pode ser negativa.")
    if flip_mode not in ("long_edge", "short_edge"):
        raise ValueError("Modo de viragem inválido (use 'long_edge' ou 'short_edge').")

    manual = _normalize_manual_positions(page_count, blank_positions)
    sequence: List[PageToken] = list(range(1, page_count + 1))

    blank_counter = 0
    applied_positions: List[int] = []

    if cover_lock and page_count >= 2 and not manual:
        remainder = (-page_count) % 4
        insert_at = page_count - 1  # mantém a última página como contracapa
        for _ in range(remainder):
            blank_counter += 1
            sequence.insert(insert_at, f"BRANCA {page_count + blank_counter}")
            applied_positions.append(insert_at + 1)
    else:
        for pos in manual:
            blank_counter += 1
            token = f"BRANCA {page_count + blank_counter}"
            idx = min(max(pos - 1, 0), len(sequence))
            sequence.insert(idx, token)
            applied_positions.append(idx + 1)

        while len(sequence) % 4 != 0:
            blank_counter += 1
            sequence.append(f"BRANCA {page_count + blank_counter}")
            applied_positions.append(len(sequence))

    total = len(sequence)
    sheet_count = total // 4
    sheets: List[dict] = []

    for i in range(sheet_count):
        layers_from_center = (sheet_count - 1) - i
        creep_mm = round(layers_from_center * paper_thickness_mm, 3)

        front = (sequence[total - 1 - 2 * i], sequence[2 * i])
        back = (sequence[2 * i + 1], sequence[total - 2 - 2 * i])

        if flip_mode == "short_edge":
            back = (back[1], back[0])

        sheets.append({
            "sheet": i + 1,
            "front": list(front),
            "back": list(back),
            "creep_mm": creep_mm,
        })

    blank_count = sum(1 for p in sequence if isinstance(p, str) and p.startswith("BRANCA"))

    return {
        "original_pages": page_count,
        "total_pages": total,
        "blank_count": blank_count,
        "blank_positions": applied_positions,
        "flip_mode": flip_mode,
        "paper_thickness_mm": paper_thickness_mm,
        "cover_lock": cover_lock,
        "sheets": sheets,
    }


def page_label(page: PageToken) -> str:
    if isinstance(page, int):
        return str(page)
    text = str(page).strip()
    if text.upper().startswith("BRANCA"):
        return "BRANCA"
    return text