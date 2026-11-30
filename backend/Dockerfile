# One image for both the API and the workers; the command decides which runs.
FROM python:3.12-slim
RUN apt-get update && apt-get install -y --no-install-recommends ffmpeg && rm -rf /var/lib/apt/lists/*
RUN useradd --create-home --uid 10001 app
WORKDIR /app
COPY pyproject.toml ./
COPY loopsend ./loopsend
RUN pip install --no-cache-dir ".[s3]"
USER app
ENV STORAGE_DIR=/tmp/loopsend PYTHONUNBUFFERED=1
EXPOSE 8000
COPY start.sh ./
CMD ["./start.sh"]
