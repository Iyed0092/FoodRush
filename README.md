# FoodRush 🍔🍕🌯

Plateforme de restauration rapide — projet universitaire de **programmation distribuée**.

Le client parcourt la carte (9 catégories, 29 produits), **personnalise** ses produits en 6 étapes (ingrédients retirés, extras, sauces, boisson, quantité), compose une **commande** de plusieurs produits, puis la valide.

Deux microservices Python, chacun avec **sa propre base PostgreSQL** :

- **Catalog Service** : produits, recettes, sauces, extras, boissons et prix ;
- **Order Service** : valide les commandes, lit les prix dans le Catalogue (gRPC) et les **fige** dans la commande. Le navigateur n'envoie jamais de prix.

Toute la communication se fait en **gRPC** (gRPC-Web depuis le navigateur, via **Envoy**). Aucun produit n'est écrit en dur dans React, et il n'y a aucun endpoint REST métier.

📄 Rapport de projet (architecture, choix, tests) : [docs/rapport.md](docs/rapport.md)

## Technologies

| Partie | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, react-router, CSS classique, protobuf-ts (client gRPC-Web) |
| Backend | Python 3.12, FastAPI (hébergement + `/health`), grpcio, Pydantic, SQLAlchemy 2, Alembic (migrations) |
| Bases de données | PostgreSQL 17 (une par service) |
| Communication | gRPC + Protocol Buffers (`contracts/catalog.proto`, `contracts/order.proto`), gRPC-Web via Envoy |
| Démarrage | Docker Compose |

## Architecture

```
Navigateur                     Docker Compose
┌──────────────┐  gRPC-Web   ┌─────────┐  gRPC   ┌───────────────────┐  SQL  ┌────────────┐
│ React (Vite) │ ──────────► │  Envoy  │ ──────► │  Catalog Service  │ ────► │ catalog-db │
│    :5173     │  HTTP/1.1   │  :8080  │         │ gRPC :50051       │       │   :5432    │
└──────────────┘             └─────────┘         │ FastAPI :8000     │       └────────────┘
                                  │              └───────────────────┘
                                  │                        ▲ GetProduct (gRPC)
                                  │  gRPC        ┌───────────────────┐  SQL  ┌────────────┐
                                  └────────────► │   Order Service   │ ────► │  order-db  │
                                                 │ gRPC :50052       │       │   :5433    │
                                                 │ FastAPI :8001     │       └────────────┘
                                                 └───────────────────┘
```

## Ports

| Port | Composant | Rôle |
|---|---|---|
| 5173 | React (Vite) | L'application dans le navigateur |
| 8080 | Envoy | Reçoit le gRPC-Web du navigateur et le route vers le bon service |
| 9901 | Envoy (admin) | Statistiques Envoy (http://localhost:9901/stats) |
| 50051 | Catalog Service | Serveur gRPC natif |
| 8000 | Catalog Service | FastAPI : http://localhost:8000/health |
| 50052 | Order Service | Serveur gRPC natif |
| 8001 | Order Service | FastAPI : http://localhost:8001/health |
| 5432 | catalog-db | Base du Catalogue |
| 5433 | order-db | Base des commandes |

## Prérequis

- Docker Desktop (démarré)
- Node.js 20 ou plus
- Python 3.10 ou plus *(facultatif : seulement pour l'autocomplétion VS Code et la régénération du code gRPC)*

## Démarrage (PowerShell, depuis le dossier `FoodRush`)

### Première fois

```powershell
# 1. Backend : 2 bases PostgreSQL + Catalog Service + Order Service + Envoy
cd infrastructure
Copy-Item .env.example .env        # puis choisissez vos mots de passe dans .env
docker compose up -d --build
cd ..

# 2. Frontend
cd frontend
npm install
npm run dev
```

Ouvrez ensuite **http://localhost:5173**.

Au démarrage, chaque service met son schéma à jour (migrations Alembic). Le Catalog Service ajoute ensuite les données de démonstration **manquantes**, sans jamais modifier ni supprimer celles qui existent.

### Mise à jour depuis la version 1

La version 2 renomme le conteneur `postgres` en `catalog-db` et les variables d'environnement :

1. Dans `infrastructure/.env`, remplacez `POSTGRES_USER`, `POSTGRES_PASSWORD` et `POSTGRES_DB` par `CATALOG_DB_USER`, `CATALOG_DB_PASSWORD` et `CATALOG_DB_NAME` (**mêmes valeurs**), puis ajoutez `ORDER_DB_USER`, `ORDER_DB_PASSWORD` et `ORDER_DB_NAME` (voir `.env.example`).
2. Lancez :
   ```powershell
   cd infrastructure
   docker compose up -d --build --remove-orphans   # --remove-orphans supprime l'ancien conteneur "postgres"
   ```

Le volume de données est conservé : les produits existants sont gardés, et la base est migrée automatiquement (nouvelles colonnes et tables, nouvelles catégories).

### Après avoir redémarré l'ordinateur

1. Lancez **Docker Desktop** : les conteneurs redémarrent seuls (`restart: unless-stopped`).
   Sinon : `cd infrastructure` puis `docker compose up -d`.
2. `cd frontend` puis `npm run dev`.

### Arrêter

```powershell
cd infrastructure
docker compose stop          # arrête les conteneurs, garde les données
docker compose down -v       # supprime aussi les deux bases (catalogue recréé au démarrage, commandes perdues)
```

> ⚠️ PostgreSQL ne lit ses identifiants qu'à la **première** création de ses données. Si vous changez un mot de passe dans `.env` après coup, faites `docker compose down -v` puis `docker compose up -d`.

### Dépendances Python en local (facultatif)

```powershell
.\.venv\Scripts\python.exe -m pip install -r services\catalog-service\requirements.txt
```

(Les deux services ont les mêmes dépendances.)

## Tests et vérifications

```powershell
cd infrastructure
docker compose exec catalog-service pytest -v       # 27 tests (Pydantic, PostgreSQL, gRPC)
docker compose exec order-service pytest -v         # 24 tests (règles, prix, transaction, gRPC avec le vrai Catalogue)
docker compose exec catalog-service alembic check   # modèles et migrations cohérents
docker compose exec order-service alembic check

docker compose exec catalog-service python -m app.grpc_client PIZZA            # produits d'une catégorie
docker compose exec catalog-service python -m app.grpc_client chicken-burger   # un produit et ses options

docker compose exec catalog-db psql -U foodrush -d foodrush -c "SELECT id, name, category, base_price_cents FROM products;"
docker compose exec order-db psql -U foodrush_orders -d orders -c "SELECT id, status, total_price_cents, created_at FROM orders;"

docker compose logs -f envoy order-service catalog-service   # suivre les appels en direct
```

(Si vous avez changé les utilisateurs ou les noms de bases dans `.env`, adaptez `-U` et `-d`.)

Frontend :

```powershell
cd frontend
npm run build    # vérification TypeScript + build de production
npm run lint
```

## Modifier un contrat gRPC

Après une modification d'un fichier `.proto` (toujours par **ajout** : ne jamais changer le numéro d'un champ existant), régénérez le code :

```powershell
# Catalog Service
cd services\catalog-service
..\..\.venv\Scripts\python.exe -m grpc_tools.protoc -I ../../contracts --python_out=app/generated --pyi_out=app/generated --grpc_python_out=app/generated ../../contracts/catalog.proto

# Order Service (il utilise aussi catalog.proto pour appeler le Catalogue)
cd ..\order-service
..\..\.venv\Scripts\python.exe -m grpc_tools.protoc -I ../../contracts --python_out=app/generated --pyi_out=app/generated --grpc_python_out=app/generated ../../contracts/order.proto ../../contracts/catalog.proto

# TypeScript (les deux contrats)
cd ..\..\frontend
npm run proto

# Reconstruire les services
cd ..\infrastructure
docker compose up -d --build
```

## Modifier le schéma d'une base

Modifiez `app/models.py`, puis créez une migration (exemple pour le Catalogue) :

```powershell
cd infrastructure
docker compose exec catalog-service alembic revision --autogenerate -m "description"
```

Le fichier est créé **dans le conteneur** (le chemin est affiché) : copiez-le dans le projet, relisez-le, puis reconstruisez le service. La migration est appliquée au démarrage suivant.

```powershell
docker compose cp catalog-service:/service/migrations/versions/<fichier>.py ..\services\catalog-service\migrations\versions\
docker compose up -d --build catalog-service
```

## Fonctionnalités

- ✅ Accueil : 9 catégories (`ListCategories`)
- ✅ Catalogue par catégorie (`ListProductsByCategory`), 29 produits avec recettes réalistes
- ✅ Personnalisation en 6 étapes (`GetProduct`) : ingrédients retirables, extras et sauces en portions (avec maximum), boisson facultative, récapitulatif avec quantité et détail des prix ; retour arrière sans perte des choix
- ✅ Commande de plusieurs produits : revoir, modifier, retirer, valider (`CreateOrder`), confirmation (`GetOrder`)
- ✅ Prix calculés et figés **par le serveur** (snapshot) ; validation complète des choix
- ✅ Bases séparées par service, migrations Alembic, données de démonstration jamais écrasées
- ✅ Design responsive, images locales sous licence libre (crédits : [frontend/public/images/CREDITS.md](frontend/public/images/CREDITS.md))
- ✅ Gestion des erreurs (service arrêté, produit inconnu, commande refusée) et tests automatisés
- ⏳ Prochaines phases : paiement, comptes clients, menus, Kubernetes

## Structure

```
FoodRush/
├── contracts/                       catalog.proto, order.proto : contrats gRPC partagés
├── services/
│   ├── catalog-service/             Microservice du catalogue (voir docs/rapport.md, section C)
│   └── order-service/               Microservice des commandes
├── frontend/                        Application React
├── infrastructure/                  docker-compose.yml, envoy.yaml, .env.example
└── docs/                            rapport.md, captures/
```
