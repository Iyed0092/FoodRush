# FoodRush

Plateforme de restauration rapide — projet universitaire de **programmation distribuée**.

Le client parcourt la carte (9 catégories, 29 produits), **personnalise** ses produits en 6 étapes (ingrédients retirés, extras, sauces, boisson, quantité), compose une **commande** de plusieurs produits, puis la valide.

Quatre microservices Python, chacun avec **sa propre base PostgreSQL** :

- **Catalog Service** : produits, recettes, sauces, extras, boissons et prix ;
- **Order Service** : valide les commandes, lit les prix dans le Catalogue (gRPC) et les **fige** dans la commande. Le navigateur n'envoie jamais de prix ;
- **Payment Service** : paiement par carte **simulé**. Il reçoit les commandes et renvoie les résultats par **événements Redis**, sans appel direct avec l'Order Service ;
- **Admin Service** : l'[espace administration](#espace-administration) (`/admin`). Il compte les ventes de chaque produit à partir des paiements réussis (événements Redis + Order Service en gRPC), et calcule chiffre d'affaires, dépenses et bénéfice.

Les appels directs se font en **gRPC** (gRPC-Web depuis le navigateur, via **Envoy**) ; les paiements passent par des **événements** (Redis Streams). Aucun produit n'est écrit en dur dans React, et il n'y a aucun endpoint REST métier.

📄 Rapport de projet (architecture, choix, tests) : [docs/rapport.md](docs/rapport.md)

## Technologies

| Partie | Technologies |
|---|---|
| Frontend | React 19, TypeScript, Vite, react-router, CSS classique, protobuf-ts (client gRPC-Web) |
| Backend | Python 3.12, FastAPI (hébergement + `/health`), grpcio, Pydantic, SQLAlchemy 2, Alembic (migrations) |
| Bases de données | PostgreSQL 17 (une par service) |
| Communication | gRPC + Protocol Buffers (`contracts/catalog.proto`, `order.proto`, `payment.proto`, `admin.proto`), gRPC-Web via Envoy |
| Événements | Redis 7.4 (Streams, consumer groups) |
| Démarrage | Docker Compose, ou Kubernetes (minikube) avec Istio |

## Architecture

```text
Navigateur
    │ gRPC-Web
    ▼
  Envoy :8080 ──gRPC──┬─► Catalog Service :50051 ──SQL──► catalog-db
                      │          ▲
                      │          │ GetProduct (gRPC)
                      ├─► Order Service :50052 ────SQL──► order-db
                      │       │          ▲
                      │       │ order.created
                      │       ▼          │ order.paid / payment.failed
                      │     Redis Streams :6379
                      │       │          ▲
                      │       ▼          │
                      ├─► Payment Service :50053 ──SQL──► payment-db
                      │
                      └─► Admin Service :50054 ────SQL──► admin-db
                              │ ◄── order.paid (Redis Streams, groupe admin-service)
                              ├─► GetOrder (gRPC) ───────────────► Order Service
                              └─► ListProductsByCategory (gRPC) ─► Catalog Service
```

Le navigateur appelle le Payment Service (via Envoy) pour saisir la carte (`SubmitPayment`) et lire le paiement (`GetPaymentByOrder`).
L'Order Service et le Payment Service communiquent **uniquement** par événements.
L'Admin Service écoute les paiements réussis (`order.paid`), lit le contenu de la commande dans l'Order Service et la carte dans le Catalogue, **en gRPC** : il ne lit aucune autre base que la sienne.

## Grille de notation

| Palier | Ce qui le valide | Fichiers |
|---|---|---|
| Microservices gRPC (bonus) | 4 services gRPC, contrats partagés | `contracts/`, `services/` |
| Docker | Un `Dockerfile` par service, images versionnées pour Docker Hub | `services/*/Dockerfile`, `frontend/Dockerfile` |
| Kubernetes (minikube) | Un Deployment et un Service par microservice | `k8s/*-service.yaml` |
| 12/20 : gateway | Istio Gateway : `/grpc/` vers Envoy, le reste vers le frontend | `k8s-istio/gateway.yaml` |
| 14/20 : deux services communiquent | Order appelle Catalog en gRPC ; Admin appelle Catalog et Order en gRPC | `services/order-service/app/catalog_client.py`, `services/admin-service/app/clients.py` |
| 15/20 : événements Redis | Order ⇄ Payment par Redis Streams ; Admin écoute `order.paid` (son propre consumer group) | `services/*/app/events.py`, `event_bus.py`, `k8s/redis.yaml` |
| 16/20 : base de données | Un PostgreSQL par service, sur volume persistant | `k8s/*-db.yaml` |
| 18/20 : sécurité | RBAC, mTLS `STRICT`, NetworkPolicy, Secrets, conteneurs non-root, Docker Hub (2FA, jeton), scan d'images (Docker Scout) | `k8s/rbac.yaml`, `k8s-istio/mtls.yaml`, `k8s/network-policies.yaml`, [Sécuriser le registry](#sécuriser-le-registry-docker-hub) |
| 20/20 : cloud | Non réalisé ; marche à suivre prête | [Déploiement cloud](#déploiement-cloud--google-kubernetes-engine-bonus-non-réalisé) |

Limite connue : `catalog-db` et `order-db` démarrent encore en root (l'image PostgreSQL passe ensuite à l'utilisateur `postgres`). `payment-db`, `admin-db`, Redis et tous les autres conteneurs sont non-root dès le départ.

## Événements

| Stream | Événement | Publié par | Consommé par (groupe) | Effet |
|---|---|---|---|---|
| `orders.events` | `order.created` | Order Service | `payment-service` | Crée un paiement `PENDING`, sans le traiter |
| `payments.events` | `order.paid` | Payment Service | `order-service` | `AWAITING_PAYMENT` ou `PAYMENT_FAILED` → `PAID` |
| `payments.events` | `order.paid` | Payment Service | `admin-service` | Lit la commande (`GetOrder`) et enregistre ses ventes |
| `payments.events` | `payment.failed` | Payment Service | `order-service` | `AWAITING_PAYMENT` → `PAYMENT_FAILED` |
| `payments.events` | `payment.failed` | Payment Service | `admin-service` | Aucun : un paiement refusé n'est pas une vente |

Chaque consumer group reçoit **tous** les événements du stream : l'Admin Service s'est ajouté sans rien changer à l'Order Service ni au Payment Service.

| Champ | Contenu |
|---|---|
| `event_id` | UUID de l'événement (identique s'il est republié) |
| `event_type` | Nom de l'événement |
| `order_id` | UUID de la commande |
| `amount_cents` | Montant en centimes |
| `occurred_at` | Date ISO 8601 (UTC) |
| `reason` | Raison du refus (`payment.failed` uniquement) |

```json
{
  "event_id": "5b0c6a3e-0f0e-4b7e-9d52-6f1b0a1f9c11",
  "event_type": "payment.failed",
  "order_id": "3611abee-429e-4506-9291-aed21dcd6f4a",
  "amount_cents": "85000",
  "occurred_at": "2026-12-14T12:40:42.950743+00:00",
  "reason": "Montant supérieur au plafond de 500 €."
}
```

- **Aucune donnée de carte** ne circule dans les événements.
- **Rien n'est perdu** : chaque événement est enregistré dans la table `outbox_events` du service, dans la même transaction que la commande ou le paiement, puis publié. Si Redis est arrêté, il est publié à son retour.
- **Doublons sans effet** : `payments.order_id` est unique, et une commande payée ne change plus de statut.
- **Reprise** : un événement est confirmé (`XACK`) seulement après son traitement. Sinon il est repris après 10 s (`XAUTOCLAIM`). Un événement illisible va dans `events.dead-letter`.

## Paiement par carte

1. `CreateOrder` enregistre la commande (`AWAITING_PAYMENT`) et publie `order.created`.
2. Le Payment Service crée un paiement `PENDING` avec le montant reçu.
3. Sur `/commandes/<id>/paiement`, le client saisit sa carte : `SubmitPayment`. Le montant n'est **pas** envoyé par le navigateur.
4. Le Payment Service répond, puis publie `order.paid` ou `payment.failed`.
5. L'Order Service met la commande à jour.

| Résultat | Réponse gRPC | Paiement | Commande | Nouvel essai |
|---|---|---|---|---|
| Saisie invalide (Luhn, date, CVV, nom) | `INVALID_ARGUMENT` | reste `PENDING` | inchangée | oui |
| Carte refusée | OK, avec la raison | reste `PENDING` | `PAYMENT_FAILED` | oui |
| Montant supérieur à 500 € (`PAYMENT_LIMIT_CENTS`) | OK, avec la raison | `FAILED` | `PAYMENT_FAILED` | non |
| Accepté | OK | `SUCCEEDED` | `PAID` | non |
| Paiement déjà réglé ou refusé définitivement | `FAILED_PRECONDITION` | inchangé | inchangée | non |
| Paiement inexistant | `NOT_FOUND` | – | – | – |

### Cartes de test

| Numéro | Résultat |
|---|---|
| `4242 4242 4242 4242` | Visa acceptée |
| `5555 5555 5555 4444` | Mastercard acceptée |
| `4000 0000 0000 0002` | Visa refusée |

Date future et CVV au choix. Toute autre carte est refusée, même valide : personne ne doit saisir une vraie carte.

### Choix de sécurité

- **Jamais conservés** : le numéro complet et le CVV n'existent qu'en mémoire, le temps de la requête. Ils ne vont ni en base, ni dans Redis, ni dans les logs, ni dans le stockage du navigateur.
- **En base** (`payment_attempts`) : marque, 4 derniers chiffres, titulaire et date d'expiration.
- **Logs** : Nginx et Envoy n'écrivent que l'URL, le Payment Service que la commande et le résultat. Les messages d'erreur ne répètent jamais la saisie, et les erreurs SQL masquent leurs valeurs.
- **Nom du titulaire** : les chiffres sont refusés, pour ne pas enregistrer un numéro saisi dans le mauvais champ.
- **Double paiement** : la ligne du paiement est verrouillée (`SELECT ... FOR UPDATE`) pendant le traitement.
- **Vérifié par les tests** : `test_card_privacy.py` cherche le numéro et le CVV dans la base, Redis, les logs et les réponses.
- **Limite** : entre le navigateur et la gateway, la connexion est en HTTP. Acceptable en local avec des cartes de test ; en production, il faudrait HTTPS sur la gateway. Dans le cluster, les échanges sont chiffrés par le mTLS.

### Tester les événements à la main

```powershell
cd infrastructure
# Ouvrir le client Redis dans le conteneur (le mot de passe y est déjà défini)
docker compose exec redis sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli'
```

```text
XADD orders.events * event_id test-1 event_type order.created order_id test-1 amount_cents 60000 occurred_at 2026-12-14T09:00:00Z
                                          # publier une fausse commande de 600 € : un paiement PENDING est créé
XREAD COUNT 10 STREAMS payments.events 0  # lire les résultats depuis le début, sans les consommer
XRANGE orders.events - +                  # lister toutes les commandes publiées
XINFO STREAM orders.events                # nombre d'événements, premier et dernier
XINFO GROUPS orders.events                # par groupe : pending = non confirmés, lag = pas encore lus
XPENDING orders.events payment-service    # détail des événements lus mais non confirmés
XRANGE events.dead-letter - +             # événements illisibles mis de côté
```

Relancez le même `XADD` : aucun second paiement n'est créé. Aucun résultat n'est publié tant qu'une carte n'a pas été saisie.

## Espace administration

Lien « Espace administration » en bas de page, ou directement :

| Page | Contenu |
|---|---|
| `/admin` | Tous les produits avec leur image et, en haut à gauche, le **nombre d'unités vendues**. Tri : les plus vendus, ordre alphabétique, les plus chers, les moins chers |
| `/admin/rentabilite` | Histogramme vertical : **ventes**, **dépenses** et **bénéfice** de chaque produit. Toute la carte ou une catégorie (pizzas, burgers…). Tri : bénéfice, ventes, marge en %. Vue tableau sous le graphique |

Une seule méthode gRPC, `AdminService.ListProductStats(category, sort)` (`contracts/admin.proto`) : le tri et les calculs sont faits par le serveur.

**D'où viennent les chiffres ?**

1. Le Payment Service publie `order.paid` (voir [Événements](#événements)).
2. L'Admin Service le reçoit dans son propre consumer group `admin-service`, puis lit les lignes de la commande dans l'Order Service (`GetOrder`, en gRPC).
3. Il enregistre chaque ligne dans sa base (`sale_lines`) : quantité, **chiffre d'affaires** (prix figé de la ligne, options comprises) et **coût de revient**, calculé à ce moment-là.
4. La page fusionne ces ventes avec la carte, lue dans le Catalog Service (`ListProductsByCategory`).

| Notion | Calcul |
|---|---|
| Ventes (chiffre d'affaires) | Total des lignes payées : produit, extras, sauces et boisson |
| Dépenses | Coût de revient (produit + extras + sauces + boisson) × quantité |
| Bénéfice | Ventes − dépenses |
| Marge | Bénéfice ÷ ventes × 100 (« — » si rien n'est vendu) |

- **Seules les commandes payées comptent** : une commande en attente ou refusée n'est pas une vente.
- **Coûts de revient** : propres à l'Admin Service (table `unit_costs`, remplie au démarrage depuis `app/cost_data.py`), car le Catalogue est public. Ce sont des **estimations** (25 à 35 % du prix de vente), pas des prix fournisseurs réels. Un article sans coût connu est estimé à 35 % de son prix.
- **Historique** : au premier démarrage, l'Admin Service relit les paiements déjà présents dans le stream, donc les ventes passées sont comptées. Un événement reçu deux fois n'est compté qu'une fois.
- **Limite** : la page n'est pas protégée par un mot de passe (il n'y a pas encore de comptes) : n'importe qui peut ouvrir `/admin`.

```powershell
cd infrastructure
docker compose exec admin-db psql -U foodrush_admin -d admin -c "SELECT product_id, sum(quantity) AS vendus, sum(revenue_cents) AS ventes, sum(cost_cents) AS depenses FROM sale_lines GROUP BY product_id ORDER BY vendus DESC;"
docker compose exec redis sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli XINFO GROUPS payments.events'   # groupes order-service et admin-service
docker compose logs -f admin-service
```

## Déploiement Kubernetes (minikube et Istio)

```text
Navigateur ─► Istio Gateway ─┬─ /        ─► frontend (Nginx + React)
                             └─ /grpc/   ─► Envoy ─► catalog, order, payment et admin
```

| Dossier | Contenu |
|---|---|
| `k8s/` | Application complète : services, bases, Redis, RBAC, NetworkPolicy. Fonctionne aussi sans Istio (port `30080`) |
| `k8s-istio/` | `k8s/`, plus l'Istio Gateway et le mTLS `STRICT` |

> **Antivirus Avast** : son analyse HTTPS remplace les certificats, ce qui bloque `kubectl`, `minikube start` et `pip` pendant `docker build` (erreurs `x509` ou `CERTIFICATE_VERIFY_FAILED`). Désactivez l'analyse HTTPS de l'Agent Web avant de commencer.

### 1. Construire et publier les images

Remplacez `rayanederridj` par votre compte Docker Hub, ici et dans `k8s/kustomization.yaml`.

```powershell
docker login    # se connecter à Docker Hub (préférez un jeton d'accès au mot de passe)

# build : construit l'image ; -t : son nom et sa version
docker build --pull -t rayanederridj/foodrush-catalog-service:1.0.1 .\services\catalog-service
docker build --pull -t rayanederridj/foodrush-order-service:1.2.1 .\services\order-service
docker build --pull -t rayanederridj/foodrush-payment-service:1.1.1 .\services\payment-service
docker build --pull -t rayanederridj/foodrush-admin-service:1.0.1 .\services\admin-service
docker build --pull -t rayanederridj/foodrush-frontend:1.3.1 --build-arg VITE_ENVOY_URL=/grpc .\frontend

# Contrôle de sécurité : liste les failles connues d'une image (inclus dans Docker Desktop)
docker scout cves rayanederridj/foodrush-payment-service:1.1.1

# push : publie l'image sur Docker Hub
docker push rayanederridj/foodrush-catalog-service:1.0.1
docker push rayanederridj/foodrush-order-service:1.2.1
docker push rayanederridj/foodrush-payment-service:1.1.1
docker push rayanederridj/foodrush-admin-service:1.0.1
docker push rayanederridj/foodrush-frontend:1.3.1
```

À chaque changement de code, augmentez la version dans la commande **et** dans le manifest : une version publiée n'est jamais réécrite.

### 2. Créer le cluster et installer Istio

```powershell
winget install Kubernetes.minikube    # une seule fois
# istioctl : https://github.com/istio/istio/releases (testé avec la version 1.32.1)

# calico : le réseau qui applique les NetworkPolicy
minikube start --driver=docker --cpus=4 --memory=6000 --cni=calico
istioctl install --set profile=default -y    # Istio et son ingress gateway
```

### 3. Déployer

```powershell
# Secrets : copiez le modèle, puis remplacez chaque mot de passe
Copy-Item .\k8s\.env.k8s.example .\.env.k8s
notepad .\.env.k8s

kubectl apply -f .\k8s\namespace.yaml    # namespace, avec injection des sidecars Istio
kubectl create secret generic foodrush-db-credentials -n foodrush `
  --from-env-file .\.env.k8s --dry-run=client -o yaml | kubectl apply -f -
kubectl create configmap foodrush-envoy -n foodrush `
  --from-file=envoy.yaml=.\infrastructure\envoy.yaml --dry-run=client -o yaml | kubectl apply -f -

kubectl apply -k .\k8s-istio                # toute l'application (sans Istio : -k .\k8s)
kubectl get pods -n foodrush --watch        # attendre 11 pods en 2/2 (application + sidecar)
```

Un ou deux redémarrages (`RESTARTS`) sont normaux au premier lancement : un service s'arrête si sa base n'est pas encore prête, et Kubernetes le relance.

Si vous aviez déjà un `.env.k8s`, ajoutez-y `PAYMENT_DB_USER`, `PAYMENT_DB_PASSWORD`, `PAYMENT_DB_NAME`, `REDIS_PASSWORD`, puis `ADMIN_DB_USER`, `ADMIN_DB_PASSWORD` et `ADMIN_DB_NAME`, et recréez le Secret.
Après une modification d'`envoy.yaml`, recréez la ConfigMap puis lancez `kubectl rollout restart deployment/envoy -n foodrush`.

### 4. Tester commande → paiement

```powershell
# Ouvre la gateway sur http://localhost:8088 (laisser la fenêtre ouverte)
kubectl port-forward -n istio-system service/istio-ingressgateway 8088:80
```

Commandez un burger, puis payez avec une [carte de test](#cartes-de-test). Sur http://localhost:8088/admin, le burger compte une vente de plus.

```powershell
kubectl logs -n foodrush deployment/order-service -c order-service --tail 20       # order.created publié, statut reçu
kubectl logs -n foodrush deployment/payment-service -c payment-service --tail 20   # paiement et résultat
kubectl exec -n foodrush order-db-0 -c postgres -- psql -U foodrush_orders -d orders -c "SELECT id, status, total_price_cents FROM orders;"
kubectl exec -n foodrush payment-db-0 -c postgres -- psql -U foodrush_payments -d payments -c "SELECT card_brand, card_last4, card_holder, failure_reason FROM payment_attempts;"
kubectl exec -n foodrush redis-0 -c redis -- sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli XINFO GROUPS orders.events'
kubectl logs -n foodrush deployment/admin-service -c admin-service --tail 20       # ventes enregistrées après order.paid

# Tests automatisés dans le cluster
kubectl exec -n foodrush deployment/order-service -c order-service -- pytest -q -p no:cacheprovider
kubectl exec -n foodrush deployment/payment-service -c payment-service -- pytest -q -p no:cacheprovider
kubectl exec -n foodrush deployment/admin-service -c admin-service -- pytest -q -p no:cacheprovider
```

### 5. Vérifier la sécurité

```powershell
# RBAC : réponses attendues no, yes, no
kubectl auth can-i get pods -n foodrush --as=system:serviceaccount:foodrush:payment-service
kubectl auth can-i get pods -n foodrush --as=lecteur --as-group=foodrush-viewers
kubectl auth can-i get secrets -n foodrush --as=lecteur --as-group=foodrush-deployers

kubectl get peerauthentication -n foodrush    # mTLS : mode STRICT

# NetworkPolicy : depuis un autre namespace, Redis doit être injoignable (TimeoutError)
kubectl run intrus -n default --image=rayanederridj/foodrush-catalog-service:1.0.1 --restart=Never -i --rm --command -- python -c "import socket; socket.create_connection(('redis.foodrush', 6379), 4)"
```

- Les services n'utilisent pas l'API Kubernetes : leurs ServiceAccounts n'ont **aucun droit** et aucun jeton n'est monté.
- Les Secrets Kubernetes sont encodés en base64, pas chiffrés. `.env.k8s` est ignoré par Git.

### Diagnostiquer et supprimer

```powershell
kubectl describe pod -n foodrush <pod>                       # pourquoi un pod ne démarre pas
kubectl get events -n foodrush --sort-by=.lastTimestamp      # derniers événements du cluster
kubectl delete -k .\k8s-istio                                # supprime l'application, garde les volumes
kubectl delete namespace foodrush                            # supprime AUSSI les données (irréversible)
```

### Sécuriser le registry Docker Hub

Sur https://hub.docker.com, menu **Account settings** (rubriques *Two-factor authentication* et *Personal access tokens*) :

1. Activez la **double authentification** (2FA) avec une application comme Google Authenticator, et gardez les codes de secours.
2. Créez un **jeton d'accès** nommé `foodrush-push`, avec les droits *Read & Write* (pas *Delete*).
3. Connectez-vous avec ce jeton au lieu du mot de passe :
   ```powershell
   docker logout
   docker login -u rayanederridj    # collez le jeton quand le mot de passe est demandé
   ```
4. Dans **Docker Scout** (menu du dépôt), activez l'analyse des images : chaque `docker push` est alors scanné automatiquement.

## Déploiement cloud : Google Kubernetes Engine (bonus, non réalisé)

Même application, même commande `kubectl apply -k`. Seul le cluster change : il est chez Google au lieu de minikube. Coût : couvert par les crédits gratuits Google Cloud ; **supprimez le cluster après la démo**.

```powershell
# 1. Google Cloud CLI : https://cloud.google.com/sdk/docs/install
gcloud auth login
gcloud config set project <ID_DU_PROJET>
gcloud services enable container.googleapis.com

# 2. Cluster avec NetworkPolicy activées (équivalent de --cni=calico)
gcloud container clusters create foodrush --zone europe-west1-b `
  --num-nodes 3 --machine-type e2-standard-2 --enable-network-policy
gcloud container clusters get-credentials foodrush --zone europe-west1-b

# 3. Istio, puis exactement les commandes de la section « 3. Déployer »
istioctl install --set profile=default -y
kubectl apply -f .\k8s\namespace.yaml
# ... Secret, ConfigMap, puis :
kubectl apply -k .\k8s-istio

# 4. Adresse publique du site (colonne EXTERNAL-IP), à ouvrir dans le navigateur
kubectl get service istio-ingressgateway -n istio-system

# 5. Après la démo : supprimer le cluster pour ne plus rien payer
gcloud container clusters delete foodrush --zone europe-west1-b
```

Sur GKE, la Gateway reçoit une **vraie adresse IP publique** (Service `LoadBalancer`) : le `port-forward` n'est plus nécessaire.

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
| 50053 | Payment Service | Serveur gRPC natif (`SubmitPayment`, `GetPaymentByOrder`) |
| 8002 | Payment Service | FastAPI : http://localhost:8002/health |
| 50054 | Admin Service | Serveur gRPC natif (`ListProductStats`) |
| 8003 | Admin Service | FastAPI : http://localhost:8003/health |
| 6379 | Redis | Bus d'événements |
| 5432 | catalog-db | Base du Catalogue |
| 5433 | order-db | Base des commandes |
| 5434 | payment-db | Base des paiements |
| 5435 | admin-db | Base des ventes et des coûts de revient |
| 30080 | frontend Kubernetes | NodePort, uniquement sans Istio (`kubectl apply -k .\k8s`) |
| 8088 | Istio Gateway | Entrée du cluster, via `kubectl port-forward` |

## Prérequis

- Docker Desktop (démarré)
- Node.js 20 ou plus
- Python 3.10 ou plus *(facultatif : seulement pour l'autocomplétion VS Code et la régénération du code gRPC)*

## Démarrage (PowerShell, depuis le dossier `FoodRush`)

### Première fois

```powershell
# 1. Backend : 4 bases PostgreSQL + Redis + Catalog, Order, Payment et Admin Services + Envoy
cd infrastructure
Copy-Item .env.example .env        # puis choisissez vos mots de passe dans .env
docker compose up -d --build
cd ..

# 2. Frontend
cd frontend
npm install
npm run dev
```

Ouvrez ensuite **http://localhost:5173** (espace administration : **http://localhost:5173/admin**).

Si votre `infrastructure/.env` date d'avant l'Admin Service, ajoutez-y `ADMIN_DB_USER`, `ADMIN_DB_PASSWORD` et `ADMIN_DB_NAME` (voir `.env.example`) : sans eux, `docker compose` refuse de démarrer.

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
docker compose down -v       # supprime aussi les bases (catalogue et coûts recréés au démarrage ; commandes, paiements et ventes perdus)
```

> ⚠️ PostgreSQL ne lit ses identifiants qu'à la **première** création de ses données. Si vous changez un mot de passe dans `.env` après coup, faites `docker compose down -v` puis `docker compose up -d`.

### Dépendances Python en local (facultatif)

```powershell
.\.venv\Scripts\python.exe -m pip install -r services\catalog-service\requirements.txt
```

(Les services ont les mêmes dépendances, plus `redis` pour Order, Payment et Admin.)

## Tests et vérifications

```powershell
cd infrastructure
docker compose exec catalog-service pytest -v       # 27 tests (Pydantic, PostgreSQL, gRPC)
docker compose exec order-service pytest -v         # 34 tests (règles, prix, transaction, événements, statuts de paiement)
docker compose exec payment-service pytest -v       # 41 tests (carte, refus, double soumission, événements, confidentialité)
docker compose exec admin-service pytest -v         # 35 tests (coûts, marge, tris, ventes, événements, gRPC)
docker compose exec catalog-service alembic check   # modèles et migrations cohérents
docker compose exec order-service alembic check
docker compose exec payment-service alembic check
docker compose exec admin-service alembic check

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

# Payment Service
cd ..\payment-service
..\..\.venv\Scripts\python.exe -m grpc_tools.protoc -I ../../contracts --python_out=app/generated --pyi_out=app/generated --grpc_python_out=app/generated ../../contracts/payment.proto

# Admin Service (il appelle aussi le Catalogue et l'Order Service)
cd ..\admin-service
..\..\.venv\Scripts\python.exe -m grpc_tools.protoc -I ../../contracts --python_out=app/generated --pyi_out=app/generated --grpc_python_out=app/generated ../../contracts/admin.proto ../../contracts/catalog.proto ../../contracts/order.proto

# TypeScript (les quatre contrats)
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
- ✅ Paiement par carte simulé (cartes de test, nouvel essai après un refus), relié aux commandes par événements Redis
- ✅ Déploiement Kubernetes avec Istio Gateway, mTLS, RBAC et NetworkPolicy
- ✅ Espace administration (`ListProductStats`) : ventes par produit avec tris, histogramme ventes / dépenses / bénéfice par produit ou par catégorie, triable par bénéfice, ventes ou marge
- ⏳ Prochaines phases : comptes clients (et accès réservé à l'administration), menus, déploiement cloud

## Structure

```
FoodRush/
├── contracts/                       catalog, order, payment et admin.proto : contrats gRPC partagés
├── services/
│   ├── catalog-service/             Microservice du catalogue (voir docs/rapport.md, section C)
│   ├── order-service/               Microservice des commandes
│   ├── payment-service/             Microservice des paiements (événements Redis)
│   └── admin-service/               Microservice de l'administration (ventes, coûts, bénéfices)
├── frontend/                        Application React
├── infrastructure/                  docker-compose.yml, envoy.yaml, .env.example
├── k8s/                             Manifests Kubernetes (Kustomize)
├── k8s-istio/                       k8s/ + Istio Gateway et mTLS
└── docs/                            rapport.md, captures/
```
