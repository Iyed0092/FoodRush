# Captures d'écran du rapport

Déposez ici vos captures avec **exactement** ces noms de fichiers : elles sont déjà référencées dans `docs/rapport.md` (section L).

| Fichier | Contenu attendu |
|---|---|
| `01-accueil.png` | Page d'accueil avec les 9 catégories |
| `02-burgers.png` | Catalogue des burgers |
| `03-pizzas.png` | Catalogue des pizzas |
| `04-postgresql.png` | Résultat d'une requête SQL sur la table `products` (conteneur `catalog-db`) |
| `05-grpc.png` | Logs du serveur gRPC / onglet Réseau du navigateur montrant un appel gRPC-Web réussi |
| `06-docker.png` | Les 5 conteneurs Docker en cours d'exécution (`docker compose ps`) |
| `07-personnalisation.png` | Personnalisation d'un produit, étape Extras |
| `08-recapitulatif.png` | Récapitulatif : quantité de produits identiques et détail des prix |
| `09-commande.png` | Page « Ma commande » avec plusieurs produits |
| `10-confirmation.png` | Page de confirmation de la commande |
| `11-order-db.png` | Résultat d'une requête SQL sur la table `orders` (conteneur `order-db`) |
| `12-commande-refusee.png` | Une commande refusée par l'Order Service, avec son message |
| `13-admin-produits.png` | Espace administration : produits avec le nombre d'unités vendues |
| `14-admin-rentabilite.png` | Espace administration : histogramme ventes / dépenses / bénéfice |
| `15-admin-db.png` | Résultat d'une requête SQL sur la table `sale_lines` (conteneur `admin-db`) |
| `16-paiement.png` | Page de paiement remplie avec la carte de test 4242 |
| `17-paiement-refuse.png` | Paiement refusé (carte 4000 0000 0000 0002) |
| `18-redis-events.png` | `XRANGE payments.events` dans Redis |
| `19-k8s-pods.png` | `kubectl get pods -n foodrush` : tous les pods en `2/2 Running` |
| `20-k8s-resources.png` | `kubectl get deploy,sts,svc -n foodrush` |
| `21-istio-gateway.png` | Le site ouvert sur http://localhost:8088 (via la Gateway Istio) |
| `22-securite.png` | `kubectl get peerauthentication,networkpolicy -n foodrush` |
| `23-acces-refuse.png` | Le pod « intrus » qui n'arrive pas à joindre Redis (`TimeoutError`) |
| `24-rbac.png` | Les commandes `kubectl auth can-i` et leurs réponses |
| `25-docker-hub.png` | Les dépôts `rayanederridj/foodrush-*` sur Docker Hub, avec leurs tags |
| `26-docker-hub-securite.png` | Docker Hub : 2FA activée et jeton d'accès créé |
| `27-scan-images.png` | Résultat de `docker scout quickview` (ou Trivy) sur une image |

À part, pour le mail (pas dans le rapport) : **une capture individuelle par personne** de l'activité Google labs de son profil.

Raccourci Windows pour une capture de zone : **Win + Maj + S**, puis collez-la dans Paint et enregistrez en PNG.
