# Image Docker de l'Order Service (réutilisable telle quelle avec Kubernetes plus tard).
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

# 8001 = FastAPI (/health) ; 50052 = gRPC
EXPOSE 8001 50052

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8001"]
