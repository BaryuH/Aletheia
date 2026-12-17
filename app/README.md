# Forensic Workbench

From the repository root, install `python -m pip install -e ".[app]"` and run:

```sh
python -m streamlit run app/streamlit_app.py --server.address localhost
```

Select a registry entry, upload a single raster image, then choose **Analyze**. The shell uses the same byte-preserving decoder and analyzer objects as the benchmark. A missing score is displayed as an abstention, not an authenticity verdict. Uploads are not saved by the application. Intended for local research use; no FastAPI service, authentication or production hosting is provided.
