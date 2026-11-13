FROM ghcr.io/typst/typst:0.15.1 AS typst
FROM python:3.12-slim

WORKDIR /app
ENV PYTHONUNBUFFERED=1 PYTHONDONTWRITEBYTECODE=1 HOME=/tmp TYPST_FONT_PATHS=/app/fonts
COPY --from=typst /bin/typst /usr/local/bin/typst
RUN python -m pip install --no-cache-dir --disable-pip-version-check ortools==9.15.6755
COPY postext-prototype/fonts/*.ttf /app/fonts/
COPY typst-layout/layout.py typst-layout/test_layout.py typst-layout/main.typ typst-layout/example.json /app/typst-layout/
COPY ai_newspaper_demo_full/assets/ /app/ai_newspaper_demo_full/assets/
USER 1000:1000
ENTRYPOINT ["python", "/app/typst-layout/layout.py"]
CMD ["/app/typst-layout/example.json", "--output", "/output"]
