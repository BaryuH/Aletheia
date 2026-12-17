"""Local forensic workbench shell. Run with streamlit run app/streamlit_app.py."""

import streamlit as st
from PIL import Image

from aletheia.analyzers.registry import create_analyzer, list_analyzers
from aletheia.core.io import MAX_BYTES, decode_image

st.set_page_config(page_title="Aletheia | Forensic Workbench")
st.title("Aletheia Forensic Workbench")
st.write("Inspect an image with a registered analyzer. Scaffold modules abstain until implemented.")
name = st.selectbox("Analyzer", list_analyzers())
upload = st.file_uploader("Evidence image", type=["jpg", "jpeg", "png", "tif", "tiff", "bmp", "webp"])
if st.button("Analyze", disabled=upload is None) and upload is not None:
    try:
        if upload.size > MAX_BYTES:
            raise ValueError(f"Upload exceeds {MAX_BYTES // (1024 * 1024)} MiB")
        image = decode_image(upload.getvalue())
    except (ValueError, OSError, Image.DecompressionBombError) as exc:
        st.error(f"Cannot decode image: {exc}")
    else:
        result = create_analyzer(name).analyze(image)
        st.image(image.rgb, caption="Input (stored orientation)")
        if result.score is None:
            st.info("No image-level verdict: this analyzer abstained.")
        else:
            st.metric("Manipulation score", f"{result.score:.3f}")
        if result.heatmap is not None:
            st.image(result.heatmap, caption="Manipulation likelihood")
        if result.details:
            st.json(result.details)
