FROM python:3.12-slim
WORKDIR /studio
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
COPY requirements.txt requirements-publish.txt requirements-media.txt ./
RUN pip install --no-cache-dir -r requirements-publish.txt -r requirements-media.txt
COPY . .
RUN mkdir -p /data /storage
ENV DATABASE_PATH=/data/studio.sqlite STORAGE_DIR=/storage APP_ENV=development
EXPOSE 8000
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
