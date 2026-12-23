# Web map and API in one image. The processed data are mounted, they are not part of the image:
#   docker build -t klima . && docker run -p 8000:8000 -v "$PWD/data:/data:ro" klima
FROM node:22-slim AS web
WORKDIR /web
COPY web/package.json web/package-lock.json ./
RUN npm ci
COPY web/ ./
RUN npx vite build

FROM python:3.12-slim
# rasterio needs libexpat, which the slim image does not carry
RUN apt-get update && apt-get install -y --no-install-recommends libexpat1 && rm -rf /var/lib/apt/lists/*
WORKDIR /app
COPY pyproject.toml README.md ./
COPY src/ src/
RUN pip install --no-cache-dir -e .
COPY --from=web /web/dist web/dist
ENV KLIMA_DATA=/data/processed KLIMA_STATES=/data/regions/states.geojson
RUN useradd --system klima
USER klima
EXPOSE 8000
HEALTHCHECK --interval=60s --timeout=5s CMD ["python", "-c", "import urllib.request as u; u.urlopen('http://127.0.0.1:8000/health', timeout=4)"]
CMD ["uvicorn", "klima.api:app", "--host", "0.0.0.0", "--port", "8000"]
