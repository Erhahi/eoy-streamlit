import base64
from pathlib import Path
from typing import Optional

import streamlit.components.v1 as components

_qr_capture = components.declare_component(
    "redtech_qr_capture",
    path=str(Path(__file__).parent / "components" / "qr_camera"),
)


def qr_camera(key: str = "qr-camera", reset_token: int = 0) -> Optional[bytes]:
    image_data = _qr_capture(key=key, reset_token=reset_token, default=None)
    if image_data is None:
        return None
    if not isinstance(image_data, str) or not image_data.startswith("data:image/"):
        raise ValueError("QR camera returned invalid image data")
    _, encoded_image = image_data.split(",", 1)
    return base64.b64decode(encoded_image, validate=True)
