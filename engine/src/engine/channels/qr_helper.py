"""Offline PNG QR code generator returning data URLs for the Electron UI."""

from __future__ import annotations

import base64
import io


def make_qr_data_url(text: str) -> str:
    """Encode text into a high-contrast PNG data URL, returning '' if qrcode is unavailable."""
    payload = str(text or "").strip()
    if not payload:
        return ""
    try:
        import qrcode  # type: ignore[import-not-found]

        qr = qrcode.QRCode(
            version=None,
            error_correction=qrcode.constants.ERROR_CORRECT_M,
            box_size=8,
            border=2,
        )
        qr.add_data(payload)
        qr.make(fit=True)
        img = qr.make_image(fill_color="#0b1020", back_color="#ffffff")
        buf = io.BytesIO()
        img.save(buf, format="PNG")
        b64 = base64.b64encode(buf.getvalue()).decode("ascii")
        return f"data:image/png;base64,{b64}"
    except Exception:  # noqa: BLE001
        return ""
