"""Image-only component: dragging, switching sides and fullscreen never rerun inference."""
from base64 import b64encode
from io import BytesIO
from pathlib import Path

import streamlit as st
from PIL import Image

HERE = Path(__file__).parent
_compare = st.components.v2.component(
    'aletheia_compare', html=(HERE / 'viewer.html').read_text('utf-8'), js=(HERE / 'viewer.js').read_text('utf-8'),
)


def photo_url(raw: bytes) -> str:
    mime = 'jpeg' if raw.startswith(b'\xff\xd8') else 'png'
    return f'data:image/{mime};base64,' + b64encode(raw).decode('ascii')


def png_url(image: Image.Image) -> str:
    with BytesIO() as buffer:
        image.save(buffer, format='PNG', compress_level=1)
        return photo_url(buffer.getvalue())


def viewer(alt, size, right, *, left=None, before='Ảnh gốc', after='Đã sửa', position=50):
    width, height = size
    _compare(data=dict(alt=alt, ratio=width / height, left=left, right=right,
                       before=before, after=after, position=position))
