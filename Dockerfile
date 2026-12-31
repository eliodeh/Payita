FROM python:3.11-slim

ENV PYTHONUNBUFFERED=1 \
    PYTHONDONTWRITEBYTECODE=1 \
    PORT=8000

WORKDIR /app

COPY requirements.txt ./
RUN pip install --no-cache-dir -r requirements.txt

# payita/ is the Python source root: its contents include the app/ package
# and the static frontend/ directory.
COPY payita/ ./
COPY alembic.ini ./alembic.ini
COPY alembic/ ./alembic/
COPY entrypoint.sh ./entrypoint.sh
RUN chmod +x ./entrypoint.sh

EXPOSE 8000

# The entrypoint first creates the MVP schema (Base.metadata.create_all) and
# then starts the API with: uvicorn app.main:app --host 0.0.0.0 --port $PORT
ENTRYPOINT ["./entrypoint.sh"]
