# Image Docker de l'Admin Service (même modèle que les autres services).
FROM python:3.12-slim

WORKDIR /service

# 1) Dépendances d'abord : Docker garde cette étape en cache tant que requirements.txt ne change pas.
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# 2) Puis le code (application, migrations du schéma, tests).
COPY pytest.ini alembic.ini ./
COPY migrations ./migrations
COPY app ./app
COPY tests ./tests

# 8003 = FastAPI (/health) ; 50054 = gRPC
EXPOSE 8003 50054

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8003"]
