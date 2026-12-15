from collections import OrderedDict
import fitz  # PyMuPDF
from PySide6.QtCore import Qt
from PySide6.QtGui import QColor, QFont, QImage, QPainter, QPen, QPixmap
from PySide6.QtWidgets import QWidget

from core.imposition import page_label


class ImpositionPreview(QWidget):
    """Pré-visualização 2-up em tempo real com miniaturas reais do PDF e cache."""

    def __init__(self, parent=None, cache_size: int = 48):
        super().__init__(parent)
        self.setMinimumHeight(280)
        self.data: dict | None = None
        self.sheet_index: int = 0
        self.side: str = "front"  # "front" ou "back"
        self.pdf_path: str | None = None
        self._doc: fitz.Document | None = None
        self._cache: OrderedDict[tuple[str, int, int], QPixmap] = OrderedDict()
        self._cache_size = cache_size

    def set_pdf_source(self, pdf_path: str | None):
        if self.pdf_path == pdf_path:
            return
        self._close_doc()
        self.pdf_path = pdf_path
        self._cache.clear()
        if pdf_path:
            try:
                self._doc = fitz.open(pdf_path)
            except Exception:
                self._doc = None
        self.update()

    def set_data(self, data: dict | None, sheet_index: int = 0, side: str | None = None):
        self.data = data
        self.sheet_index = max(0, sheet_index)
        if side in ("front", "back"):
            self.side = side
        self.update()

    def set_side(self, side: str):
        if side in ("front", "back") and self.side != side:
            self.side = side
            self.update()

    def _close_doc(self):
        if self._doc is not None:
            try:
                self._doc.close()
            except Exception:
                pass
            self._doc = None

    def closeEvent(self, event):
        self._close_doc()
        super().closeEvent(event)

    def _render_pdf_page(self, page_num: int, target_w: int, target_h: int) -> QPixmap | None:
        if self._doc is None or not self.pdf_path:
            return None
        idx = page_num - 1
        if idx < 0 or idx >= len(self._doc):
            return None

        # Agrupa escala em passos de 40px para manter o cache rápido ao redimensionar
        bucket = (max(80, (target_w // 40) * 40), max(80, (target_h // 40) * 40))
        key = (self.pdf_path, idx, bucket[0])
        cached = self._cache.get(key)
        if cached is not None:
            self._cache.move_to_end(key)
            return cached

        page = self._doc[idx]
        rect = page.rect
        zoom = min(bucket[0] / max(rect.width, 1.0), bucket[1] / max(rect.height, 1.0))
        zoom = max(0.15, min(zoom, 2.0))
        pix = page.get_pixmap(matrix=fitz.Matrix(zoom, zoom), alpha=False)

        img = QImage(pix.samples, pix.width, pix.height, pix.stride, QImage.Format.Format_RGB888)
        pixmap = QPixmap.fromImage(img.copy())

        self._cache[key] = pixmap
        self._cache.move_to_end(key)
        while len(self._cache) > self._cache_size:
            self._cache.popitem(last=False)
        return pixmap

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)

        painter.fillRect(self.rect(), QColor("#f8fafc"))

        if not self.data or not self.data.get("sheets"):
            painter.setPen(QColor("#64748b"))
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "Sem dados para pré-visualizar")
            return

        sheets = self.data["sheets"]
        sh = sheets[min(self.sheet_index, len(sheets) - 1)]
        left_tok, right_tok = sh[self.side]

        pad = 16
        gap = 8
        avail_w = max(120, self.width() - pad * 2)
        avail_h = max(120, self.height() - pad * 2 - 24)

        # Proporção 2-up paisagem
        sheet_w = avail_w
        sheet_h = min(avail_h, int(sheet_w * 0.68))
        x0 = (self.width() - sheet_w) // 2
        y0 = pad + (avail_h - sheet_h) // 2

        # Moldura da folha
        painter.setPen(QPen(QColor("#334155"), 1.2))
        painter.setBrush(QColor("#ffffff"))
        painter.drawRoundedRect(x0, y0, sheet_w, sheet_h, 4, 4)

        # Linha central de dobra
        mid_x = x0 + sheet_w // 2
        painter.setPen(QPen(QColor("#94a3b8"), 1, Qt.PenStyle.DashLine))
        painter.drawLine(mid_x, y0, mid_x, y0 + sheet_h)

        slot_w = (sheet_w - gap) // 2
        slots = [
            (x0 + 2, y0 + 2, slot_w - 2, sheet_h - 4, left_tok),
            (mid_x + gap // 2, y0 + 2, slot_w - 2, sheet_h - 4, right_tok),
        ]

        font = QFont("Segoe UI", 11, QFont.Weight.Bold)
        painter.setFont(font)

        for sx, sy, sw, sh_px, token in slots:
            painter.setPen(QPen(QColor("#cbd5e1"), 1))
            painter.setBrush(QColor("#f1f5f9"))
            painter.drawRect(sx, sy, sw, sh_px)

            label = page_label(token)
            if isinstance(token, int):
                pm = self._render_pdf_page(token, sw - 12, sh_px - 28)
                if pm and not pm.isNull():
                    scaled = pm.scaled(
                        sw - 12,
                        sh_px - 28,
                        Qt.AspectRatioMode.KeepAspectRatio,
                        Qt.TransformationMode.SmoothTransformation,
                    )
                    px = sx + (sw - scaled.width()) // 2
                    py = sy + 6 + (sh_px - 28 - scaled.height()) // 2
                    painter.drawPixmap(px, py, scaled)
                # Badge só com o número
                painter.setPen(QColor("#0f172a"))
                painter.drawText(sx, sy + sh_px - 22, sw, 20, Qt.AlignmentFlag.AlignCenter, label)
            else:
                painter.setPen(QColor("#64748b"))
                painter.drawText(sx, sy, sw, sh_px, Qt.AlignmentFlag.AlignCenter, label)

        side_txt = "FRENTE" if self.side == "front" else "VERSO"
        painter.setPen(QColor("#173b61"))
        painter.setFont(QFont("Segoe UI", 9, QFont.Weight.DemiBold))
        painter.drawText(
            x0, y0 + sheet_h + 6, sheet_w, 18,
            Qt.AlignmentFlag.AlignCenter,
            f"Folha {sh['sheet']} • {side_txt} • {page_label(left_tok)} | {page_label(right_tok)}"
        )