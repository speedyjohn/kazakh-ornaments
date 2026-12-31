FROM python:3.13-slim

WORKDIR /app
COPY pyproject.toml ./
COPY ornaments ./ornaments
RUN pip install --no-cache-dir .

ENV PORT=80
CMD ["sh", "-c", "exec uvicorn ornaments.app:app --host 0.0.0.0 --port $PORT"]
