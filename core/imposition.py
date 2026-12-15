from dataclasses import dataclass
from enum import Enum
from typing import Iterable, List, Optional, Union

PageToken = Union[int, str]


class BindingMode(str, Enum):
    SADDLE_STITCH = "saddle_stitch"
    PERFECT_BOUND = "perfect_bound"


@dataclass(frozen=True)
class SheetImposition:
    sheet: int
    signature: int
    front: tuple[PageToken, PageToken]
    back: tuple[PageToken, PageToken]
    creep_mm: float = 0.0
    role: str = "body"  # "cover" | "body"


def _normalize_manual_positions(
    page_count: int,
    blank_positions: Optional[Iterable[int]],
) -> List[int]:
    if blank_positions is None:
        return []
    positions = sorted({int(p) for p in blank_positions})
    max_allowed = page_count + len(positions) + 8
    if any(p < 1 or p > max_allowed for p in positions):
        raise ValueError("Uma posição manual está fora do intervalo permitido.")
    return positions


def _build_signature_sheets(
    tokens: List[PageToken],
    signature_index: int,
    sheet_start_num: int,
    paper_thickness_mm: float,
    flip_mode: str,
    role: str,
    apply_creep: bool,
) -> List[dict]:
    total = len(tokens)
    sheet_count = total // 4
    sheets: List[dict] = []

    for i in range(sheet_count):
        layers_from_center = (sheet_count - 1) - i
        creep_mm = round(layers_from_center * paper_thickness_mm, 3) if apply_creep else 0.0

        front = (tokens[total - 1 - 2 * i], tokens[2 * i])
        back = (tokens[2 * i + 1], tokens[total - 2 - 2 * i])

        if flip_mode == "short_edge":
            back = (back[1], back[0])

        sheets.append({
            "sheet": sheet_start_num + i,
            "signature": signature_index,
            "front": list(front),
            "back": list(back),
            "creep_mm": creep_mm,
            "role": role,
        })
    return sheets


def impose_booklet(
    page_count: int,
    binding_mode: BindingMode = BindingMode.SADDLE_STITCH,
    signature_size: int = 16,
    blank_positions: Optional[Iterable[int]] = None,
    blank_inside_front_cover: bool = False,
    blank_inside_back_cover: bool = False,
    separate_cover: bool = False,
    paper_thickness_mm: float = 0.10,
    spine_thickness_mm: float = 0.0,
    flip_mode: str = "long_edge",
    cover_lock: bool = True,
) -> dict:
    if not isinstance(page_count, int) or page_count < 1:
        raise ValueError("O número de páginas deve ser maior que zero.")
    if signature_size not in (4, 8, 16, 32):
        raise ValueError("Tamanho de assinatura inválido (use 4, 8, 16 ou 32).")
    if flip_mode not in ("long_edge", "short_edge"):
        raise ValueError("Modo de viragem inválido (use 'long_edge' ou 'short_edge').")

    manual = _normalize_manual_positions(page_count, blank_positions)
    seq: List[PageToken] = list(range(1, page_count + 1))
    blank_counter = 0
    applied_positions: List[int] = []

    def insert_blank_at(idx: int):
        nonlocal blank_counter
        blank_counter += 1
        token = f"BRANCA {page_count + blank_counter}"
        pos_idx = min(max(idx, 0), len(seq))
        seq.insert(pos_idx, token)
        applied_positions.append(pos_idx + 1)

    # Casos comuns de verso da capa em branco (página 2 e/ou penúltima)
    if blank_inside_front_cover and len(seq) >= 1:
        insert_blank_at(1)  # logo após a capa (página 1)
    if blank_inside_back_cover and len(seq) >= 2:
        insert_blank_at(len(seq) - 1)  # logo antes da contracapa

    # Posições manuais adicionais
    for pos in manual:
        insert_blank_at(pos - 1)

    # Separação opcional da capa (1.ª e última páginas reais)
    cover_info = None
    body_seq: List[PageToken] = list(seq)

    if separate_cover and len(seq) >= 2:
        front_cover = seq[0]
        back_cover = seq[-1]
        body_seq = seq[1:-1]
        cover_info = {
            "front_cover": front_cover,
            "back_cover": back_cover,
            "spine_mm": round(spine_thickness_mm, 2),
        }

    sheets: List[dict] = []

    if binding_mode == BindingMode.SADDLE_STITCH:
        if not separate_cover and cover_lock and page_count >= 2 and not manual:
            remainder = (-len(body_seq)) % 4
            insert_at = max(len(body_seq) - 1, 0)
            for _ in range(remainder):
                blank_counter += 1
                body_seq.insert(insert_at, f"BRANCA {page_count + blank_counter}")
                applied_positions.append(insert_at + 1)
        else:
            while len(body_seq) % 4 != 0:
                blank_counter += 1
                body_seq.append(f"BRANCA {page_count + blank_counter}")
                applied_positions.append(len(body_seq))

        sheets = _build_signature_sheets(
            tokens=body_seq,
            signature_index=1,
            sheet_start_num=1,
            paper_thickness_mm=paper_thickness_mm,
            flip_mode=flip_mode,
            role="cover" if (not separate_cover and cover_lock) else "body",
            apply_creep=True,
        )
        if sheets and not separate_cover and cover_lock:
            sheets[0]["role"] = "cover"
            for sh in sheets[1:]:
                sh["role"] = "body"
    else:
        # Lombada quadrada: divide o miolo em assinaturas/cadernos independentes
        if len(body_seq) == 0:
            body_seq = ["BRANCA"]
        sig_index = 0
        sheet_num = 1
        for start in range(0, len(body_seq), signature_size):
            sig_index += 1
            chunk = list(body_seq[start : start + signature_size])
            while len(chunk) % 4 != 0:
                blank_counter += 1
                chunk.append(f"BRANCA {page_count + blank_counter}")
                applied_positions.append(len(chunk))
            sig_sheets = _build_signature_sheets(
                tokens=chunk,
                signature_index=sig_index,
                sheet_start_num=sheet_num,
                paper_thickness_mm=paper_thickness_mm,
                flip_mode=flip_mode,
                role="body",
                apply_creep=False,  # em cadernos colados, usa-se reserva de cola/lombada
            )
            sheets.extend(sig_sheets)
            sheet_num += len(sig_sheets)

    # Conta brancas considerando capa separada se houver
    all_tokens = list(body_seq)
    if cover_info:
        all_tokens.extend([cover_info["front_cover"], cover_info["back_cover"]])

    blank_count = sum(1 for p in all_tokens if isinstance(p, str) and p.startswith("BRANCA"))

    return {
        "original_pages": page_count,
        "total_pages": len(all_tokens),
        "blank_count": blank_count,
        "blank_positions": applied_positions,
        "binding_mode": binding_mode.value,
        "signature_size": signature_size,
        "separate_cover": separate_cover,
        "cover": cover_info,
        "flip_mode": flip_mode,
        "paper_thickness_mm": paper_thickness_mm,
        "spine_thickness_mm": spine_thickness_mm,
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