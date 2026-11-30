FROM python:3.12-slim
WORKDIR /srv/volunteer-route
COPY backend/requirements.txt backend/requirements.txt
RUN pip install --no-cache-dir -r backend/requirements.txt
COPY backend/app backend/app
COPY data/fixtures data/fixtures
COPY deploy/signals data/signals
RUN useradd --create-home volunteer && chown volunteer /srv/volunteer-route
USER volunteer
ENV PYTHONPATH=/srv/volunteer-route/backend PYTHONUNBUFFERED=1 SIGNAL_INDEX=/srv/volunteer-route/data/signals/ua.sqlite3
CMD ["sh","-c","uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000} --no-access-log"]
