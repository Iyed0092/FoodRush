# FoodRush — Rapport de projet

*Projet universitaire de programmation distribuée*

| Version | Contenu |
|---|---|
| 1 | Catalog Service (3 catégories, 9 produits) et deux pages React : catégories et catalogue |
| 2 | Catalogue enrichi (9 catégories, 29 produits, sauces, extras, boissons), parcours de personnalisation en 6 étapes, commande à plusieurs produits, **Order Service** (second microservice, sa propre base, prix figés côté serveur) |
| Suite | **Admin Service** : ventes, dépenses et bénéfice par produit (section N) ; **Payment Service** et événements Redis (section O) ; **Kubernetes et Istio** (section P) ; **sécurité du cluster** (section Q) |

**Correspondance avec le barème** : voir la [section R](#r-correspondance-avec-le-barème).

---

## A. Présentation du projet

**FoodRush** est une plateforme de restauration rapide : le client parcourt la carte, personnalise ses produits (retirer des ingrédients, ajouter extras, sauces et boisson), compose une commande de plusieurs produits puis la valide.

L'application est un **système distribué** : plusieurs programmes indépendants (des *services*) communiquent par le réseau, en gRPC. La version 2 compte **deux microservices**, chacun propriétaire de son domaine et de sa base de données :

- le **Catalog Service** : ce qui est vendu (produits, recettes, options, prix) ;
- l'**Order Service** : ce qui a été commandé (commandes, lignes, prix au moment de la commande).

### Fonctionnalités réalisées

| Fonctionnalité | Détail |
|---|---|
| Accueil | 9 catégories avec photo : Burgers, Pizzas, Wraps, French tacos, Sandwichs, Poulet frit, Salades, Bowls, Desserts |
| Catalogue | Les produits d'une catégorie (photo, nom, prix, description, recette) ; chaque carte mène à la personnalisation |
| Personnalisation | 6 étapes : produit, ingrédients retirables, extras (plusieurs, en portions), sauces (plusieurs, en portions), boisson facultative, récapitulatif avec quantité et détail des prix |
| Commande | Plusieurs produits personnalisés ; chacun peut être revu, modifié ou retiré ; envoi à l'Order Service ; page de confirmation |
| Données réelles | 29 produits, 20 sauces, 30 extras, 8 boissons dans PostgreSQL ; aucune donnée produit dans React |
| Sécurité des prix | Le navigateur n'envoie **que des identifiants et des quantités** ; l'Order Service lit les prix dans le Catalogue (gRPC) et les **fige** dans la commande |
| Évolution des bases | Migrations Alembic ; une base existante est mise à jour sans perte ni écrasement |
| Tests | 27 tests (Catalog) + 24 tests (Order), tous exécutés avec succès, plus un parcours navigateur automatisé |

Réalisés depuis la version 2 : l'**Admin Service** (espace administration, [section N](#n-ladmin-service)), le paiement par carte simulé relié aux commandes par événements Redis (**Payment Service**, [section O](#o-le-payment-service-et-les-événements-redis)), le déploiement **Kubernetes avec Istio** ([section P](#p-kubernetes-et-istio)) et la **sécurisation du cluster** ([section Q](#q-sécurité)).

Ne sont **pas** réalisés : comptes clients, authentification, menus (formules), déploiement cloud.

---

## B. Architecture

```mermaid
flowchart LR
    subgraph Navigateur
        R["React + TypeScript<br/>(Vite, port 5173)"]
    end
    subgraph Docker Compose
        E["Envoy<br/>port 8080"]
        C["Catalog Service (Python)<br/>gRPC : 50051<br/>FastAPI /health : 8000"]
        O["Order Service (Python)<br/>gRPC : 50052<br/>FastAPI /health : 8001"]
        PC[("catalog-db<br/>PostgreSQL<br/>port 5432")]
        PO[("order-db<br/>PostgreSQL<br/>port 5433")]
    end
    R -- "gRPC-Web (HTTP/1.1)" --> E
    E -- "/catalog.CatalogService/*<br/>gRPC (HTTP/2)" --> C
    E -- "/order.OrderService/*<br/>gRPC (HTTP/2)" --> O
    O -- "GetProduct<br/>gRPC natif" --> C
    C -- SQL --> PC
    O -- SQL --> PO
```

### Les composants

| Composant | Rôle |
|---|---|
| **React** | L'interface. Elle ne contient **aucune** donnée de produit ni aucun prix de référence : elle les demande au Catalog Service. |
| **Envoy** | Le *proxy* : il traduit le gRPC-Web du navigateur en gRPC natif et **route** chaque appel vers le bon service selon le nom du service gRPC dans l'URL (section H). |
| **Catalog Service** | Expose la carte : catégories, produits d'une catégorie, et un produit avec toutes ses options (`GetProduct`). |
| **Order Service** | Valide une commande, calcule les prix à partir du Catalogue, enregistre la commande et la relit (`CreateOrder`, `GetOrder`). |
| **catalog-db / order-db** | Deux conteneurs PostgreSQL distincts, un par microservice. |
| **gRPC** | Le protocole de communication, entre le navigateur et les services (via Envoy) **et entre les services** (Order → Catalog). |

### Pourquoi deux bases de données ?

Le principe *database per service* : chaque microservice est **seul** à lire et écrire sa base. L'Order Service n'a **aucun** accès à `catalog-db` ; s'il a besoin d'un produit ou d'un prix, il le **demande** au Catalog Service par gRPC.

Bénéfices :

- **Indépendance** : on peut changer le schéma du Catalogue sans casser l'Order Service, tant que le contrat gRPC `catalog.proto` est respecté.
- **Responsabilité claire** : le Catalogue est la seule source de vérité des prix ; l'Order Service, celle des commandes.
- **Pannes isolées** : si `order-db` tombe, la carte reste consultable.

Conséquence : il n'y a **pas de clé étrangère** entre les deux bases. Une commande référence `chicken-burger` par son identifiant, sous forme de **référence logique** (une simple chaîne), et c'est la validation applicative, via gRPC, qui garantit qu'il existe au moment de la commande.

### Pourquoi l'Order Service est un microservice et pas une page de plus

Le catalogue et les commandes sont deux **domaines métier** différents : ils n'évoluent pas au même rythme, n'ont pas les mêmes données et pas les mêmes règles (une commande ne doit jamais changer, la carte change souvent). À l'inverse, nos 5 pages React (accueil, catalogue, personnalisation, commande, confirmation) restent **une seule application** frontend : ce sont des vues, pas des domaines.

---

## C. Organisation du code

```
FoodRush/
├── contracts/
│   ├── catalog.proto              Contrat gRPC du Catalogue (étendu en v2 : options, GetProduct)
│   └── order.proto                Contrat gRPC des commandes (nouveau)
├── services/
│   ├── catalog-service/
│   │   ├── app/
│   │   │   ├── main.py            FastAPI : migrations + seed puis serveur gRPC
│   │   │   ├── schemas.py         Pydantic : Category, Ingredient, BasicProduct, Sauce, Extra, Beverage, ProductDetails
│   │   │   ├── models.py          SQLAlchemy : produits, ingrédients, options, tables d'association
│   │   │   ├── demo_data.py       La carte de démonstration (29 produits, 58 options)
│   │   │   ├── seed.py            Insère ce qui manque, sans jamais modifier l'existant
│   │   │   ├── database.py        Connexion + upgrade_schema() (Alembic)
│   │   │   ├── catalog_service.py Logique métier
│   │   │   ├── grpc_server.py     Serveur gRPC
│   │   │   ├── grpc_client.py     Client gRPC en ligne de commande
│   │   │   └── generated/         Code généré depuis catalog.proto
│   │   ├── migrations/versions/   0001 schéma initial, 0002 options, 0003 ordre des recettes
│   │   ├── alembic.ini
│   │   └── tests/
│   └── order-service/
│       ├── app/
│       │   ├── main.py            FastAPI : migrations puis serveur gRPC (port 50052)
│       │   ├── schemas.py         Pydantic : demandes (sans prix) et commande enregistrée (avec prix)
│       │   ├── models.py          SQLAlchemy : orders, order_items et 4 tables de détail
│       │   ├── order_service.py   Validation, calcul des prix, transaction
│       │   ├── catalog_client.py  Client gRPC vers le Catalog Service
│       │   ├── grpc_server.py     Serveur gRPC : CreateOrder, GetOrder
│       │   ├── database.py
│       │   └── generated/         Code généré depuis order.proto ET catalog.proto
│       ├── migrations/versions/   0001 tables des commandes
│       └── tests/
├── frontend/src/
│   ├── App.tsx                    Fournisseur de commande, en-tête, routes
│   ├── pages/                     CategoriesPage, ProductsPage, CustomizePage, CartPage, OrderConfirmationPage
│   ├── components/                Cartes, SiteHeader, QuantityStepper, PriceDetails, customize/ (étapes)
│   ├── cart/                      Commande en cours : types, contexte React, sauvegarde localStorage
│   ├── services/                  catalogApi.ts, orderApi.ts : les seuls fichiers qui parlent au backend
│   ├── pricing.ts                 Formatage des prix et prix estimé (affichage uniquement)
│   └── generated/                 Code TypeScript généré depuis les deux .proto
├── infrastructure/                docker-compose.yml (5 conteneurs), envoy.yaml, .env.example
└── docs/                          rapport.md, captures/
```

Les deux services Python suivent **la même organisation** (schémas, modèles, logique métier, serveur gRPC, migrations, tests) : qui connaît l'un se repère immédiatement dans l'autre.

```
grpc_server.py      « Je parle gRPC »         convertit protobuf <-> Pydantic, traduit les erreurs en codes gRPC
      │
xxx_service.py      « Je connais le métier »   règles, calculs, transaction
      │
models.py           « Je décris les tables »   classes Python <-> tables SQL
```

---

## D. Recherche et enrichissement du catalogue

### Démarche

Pour que les recettes, portions et prix soient **crédibles**, nous avons consulté des fiches de recettes, des guides professionnels et des tableaux nutritionnels, puis construit **notre propre carte** (noms, compositions et prix originaux, aucune carte d'enseigne recopiée).

| Produit | Ce que dit la recherche | Ce que nous avons retenu |
|---|---|---|
| Pizza (≈ 30 cm) | Guide Ooni : pâton de 250 g, ≈ 80 g de sauce, ≈ 100 g de fromage, ≈ 75 g de garniture | 1 pâte, sauce tomate 80 g, mozzarella 80–100 g |
| French tacos | 400 à 600 g au total ; recettes maison : ≈ 100 g de frites, 75–100 g de viande, sauce fromagère | Frites 100 g, viande 100–150 g, sauce fromagère 60 g, galette non retirable |
| Tenders | 40 à 51 g pièce | 5 tenders, comptés à la pièce |
| Poke bowl | 150–200 g de riz cuit, ≈ 110 g (4 oz) de saumon, 50–100 g d'edamame | Riz 180 g, saumon 120 g, edamame 40 g |
| Burrito bowl | ≈ 1 tasse de riz, ≈ 70 g (2,5 oz) de haricots | Riz 160 g, haricots noirs 70 g |
| Club sandwich | 3 tranches de pain, ≈ 57 g de poulet | 3 tranches, poulet 90 g (portion « restaurant ») |
| Salade César | Portions de restaurant de 350 à 500 g | ≈ 305 g (romaine 120 g, poulet 100 g…), portion volontairement légère, complétée par les extras |

Sources consultées : support.ooni.com (guide des quantités pour pizza), les-calories.com, dubocalalassiette.fr (French tacos), forum PMQ Pizza Magazine, chefsresource, sweat.com, livingchirpy, momables, sparkpeople (portions et fiches recettes).

Les **prix des options** (extras, sauces) des enseignes françaises ne sont pas publiés de manière exploitable : nous les avons fixés nous-mêmes, de manière **cohérente** entre eux (une portion de sauce 0,30–0,80 €, un fromage 0,80–1,50 €, une viande supplémentaire 2,50–3,50 €, une boisson 2,00–3,50 €).

### La carte

| Catégorie | Produits (prix de base) |
|---|---|
| Burgers | Chicken Burger 8,50 € · Veggie Burger 8,90 € · Beef Burger 9,50 € · Bacon BBQ Burger 11,50 € |
| Pizzas | Margherita 10,00 € · Végétarienne 11,50 € · Reine 11,90 € · Pepperoni 12,50 € |
| Wraps | Falafel 7,20 € · Chicken 7,50 € · Beef 7,90 € |
| French tacos | Tacos Poulet 8,50 € · Tacos Cordon Bleu 8,90 € · Tacos Mixte Gratiné 11,90 € |
| Sandwichs | Bánh mì Porc Caramélisé 8,50 € · Club Sandwich Poulet 8,90 € · Philly Cheesesteak 10,90 € |
| Poulet frit | Tenders ×5 7,90 € · Hot Wings ×8 8,90 € · Bucket (6 morceaux) 14,90 € |
| Salades | Grecque 8,90 € · César Poulet 9,90 € · Chèvre Chaud 10,90 € |
| Bowls | Buddha Bowl Tofu 10,90 € · Burrito Bowl Poulet 11,50 € · Poke Bowl Saumon 12,90 € |
| Desserts | Brownie Chocolat Noir 3,90 € · Tiramisu Maison 4,50 € · Cheesecake New-Yorkais 4,90 € |

Les 9 produits de la version 1 sont **inchangés** (mêmes identifiants, mêmes prix) : les liens, captures et tests existants restent valables.

### Règles de composition

- **Ingrédients retirables** : on peut retirer ce qui **garnit** un produit (tomate, oignons, sauce de la recette…), jamais ce qui le **définit** (pain, galette, pâte, viande principale, riz d'un bowl). Exemple : le Chicken Burger a 5 ingrédients dont 3 retirables ; le Cheesecake n'en a aucun.
- **Options compatibles** : chaque produit ne propose que des sauces et extras qui ont du sens. Pas de bacon sur la pizza végétarienne, pas de sauce algérienne sur un brownie, mais une boule de glace vanille ou un coulis de fruits rouges. Les familles partagent des groupes d'options (`BURGER_SAUCES`, `TACOS_EXTRAS`, `DESSERT_SAUCES`…), ce qui garde `demo_data.py` lisible.
- **Boissons** : les 8 boissons sont proposées avec **tous** les produits (section F).

| Données | Nombre |
|---|---|
| Produits | 29 (au moins 3 par catégorie) |
| Ingrédients de recettes | 145 |
| Sauces / extras / boissons | 20 / 30 / 8 |
| Associations produit ↔ sauce / produit ↔ extra | 138 / 156 |

### Images

Les 20 nouvelles photos viennent, comme les 9 premières, de **Wikimedia Commons**, sous licence CC0, domaine public, CC BY ou CC BY-SA. Chaque image a été choisie pour **correspondre réellement** au produit (une French tacos est une French tacos, pas un taco mexicain), vérifiée à l'œil, recadrée en 4:3 et réduite à 800×600 pour rester légère. Les auteurs, liens et licences des 29 images sont listés dans [frontend/public/images/CREDITS.md](../frontend/public/images/CREDITS.md). Les photos sans droits clairs (banques d'images, sites d'enseignes) ont été écartées.

---

## E. Modélisation orientée objet

### Catalogue

```mermaid
classDiagram
    class Category {
        <<enumeration>>
        BURGER
        PIZZA
        WRAP
        FRENCH_TACOS
        SANDWICH
        FRIED_CHICKEN
        SALAD
        BOWL
        DESSERT
    }
    class BasicProduct {
        id: str
        name: str
        category: Category
        base_price_cents: int
        image_url: str
        description: str
        ingredients: list~Ingredient~
    }
    class Ingredient {
        id: str
        name: str
        quantity: int
        unit: g | ml | piece
        removable: bool
    }
    class CustomizationOption {
        id: str
        name: str
        quantity: int
        unit: g | ml | piece
        price_cents: int
        max_quantity: int
    }
    class Sauce
    class Extra
    class Beverage
    class ProductDetails {
        product: BasicProduct
        sauces: list~Sauce~
        extras: list~Extra~
        beverages: list~Beverage~
    }
    BasicProduct --> Category
    BasicProduct *-- "1..*" Ingredient : recette
    CustomizationOption <|-- Sauce
    CustomizationOption <|-- Extra
    CustomizationOption <|-- Beverage
    ProductDetails --> BasicProduct
    ProductDetails --> "*" Sauce : autorisées
    ProductDetails --> "*" Extra : autorisés
    ProductDetails --> "*" Beverage
```

### Des attributs qui ont le même sens partout

En version 1, `Sauce`, `Extra` et `Beverage` étaient seulement déclarées, avec des attributs incohérents : `Sauce` avait une `quantity` mais pas d'unité, et `Extra` n'avait ni quantité ni unité. En version 2, **les trois sont vendues à la portion** et partagent exactement les mêmes attributs :

| Attribut | Sens | Exemple (Cheddar) |
|---|---|---|
| `quantity` + `unit` | Contenu d'**une** portion standard | 30 g |
| `price_cents` | Prix d'**une** portion, en centimes | 100 (= 1,00 €) |
| `max_quantity` | Nombre maximal de portions par produit | 3 |

Décisions :

- **`price_per_unit_cents` est renommé `price_cents`.** Le mot « unit » prêtait à confusion avec `unit` (g, ml, pièce) : on pouvait croire à un prix par gramme. Le prix est celui d'**une portion**, et le nom le dit maintenant.
- **Héritage d'une classe commune `CustomizationOption`.** Les trois classes ont la même structure et les mêmes règles de validation (`quantity > 0`, `price_cents >= 0`, unité parmi `g`, `ml`, `piece`) : on les écrit une seule fois. Les trois sous-classes restent distinctes, car ce ne sont pas les mêmes objets métier : une sauce n'est jamais proposée comme boisson.
- **`unit` est un `Literal["g", "ml", "piece"]`**, partagé avec `Ingredient` : une unité inconnue (`"kg"`) est refusée par Pydantic (testé).
- **Le nombre de portions choisi par le client n'est pas dans ces classes** : c'est une information de la **commande**, stockée par l'Order Service. Le Catalogue décrit ce qui est vendu, pas ce qui a été acheté.
- **Les prix restent des entiers en centimes**, pour éviter les erreurs d'arrondi des nombres décimaux (`0.1 + 0.2 = 0.30000000000000004`).
- **`ProductDetails`** regroupe la réponse de `GetProduct` : le produit et **ce qui peut lui être ajouté**.

### Pydantic ou SQLAlchemy : rappel

| | Pydantic (`schemas.py`) | SQLAlchemy (`models.py`) |
|---|---|---|
| Rôle | Décrire et **valider** les données métier | Décrire les **tables** PostgreSQL |
| Une instance représente… | un objet métier | une **ligne** de table |
| Vérifie les valeurs ? | Oui (`price_cents=-10` ou `unit="kg"` lèvent une erreur) | Non (seulement les types de colonnes) |
| Exemples | `Sauce`, `ProductDetails`, `Order` | `SauceRow`, `OrderItemRow` |

Le passage de l'une à l'autre reste explicite : `Sauce.model_validate(row)` grâce à `from_attributes=True`.

### Commandes

L'Order Service distingue **deux familles** de classes. C'est la décision la plus importante de sa modélisation :

```mermaid
classDiagram
    direction LR
    namespace Demande_du_client {
        class ItemRequest {
            base_product_id: str
            quantity: int  [1..20]
            removed_ingredient_ids: list~str~
            extras: list~OptionChoice~
            sauces: list~OptionChoice~
            beverage: OptionChoice | None
        }
        class OptionChoice {
            id: str
            quantity: int
        }
    }
    namespace Commande_enregistree {
        class Order {
            id: str
            items: list~OrderItem~
            total_price_cents: int
            status: OrderStatus
            created_at: datetime
        }
        class OrderItem {
            id: str
            base_product: SelectedBaseProduct
            removed_ingredient_ids: list~str~
            extras: list~SelectedExtra~
            sauces: list~SelectedSauce~
            beverage: SelectedBeverage | None
            total_price_cents: int
        }
        class SelectedBaseProduct {
            base_product_id: str
            quantity: int
            unit_price_cents: int
        }
        class SelectedExtra {
            extra_id: str
            quantity: int
            unit_price_cents: int
        }
        class SelectedSauce {
            sauce_id: str
            quantity: int
            unit_price_cents: int
        }
        class SelectedBeverage {
            beverage_id: str
            quantity: int
            unit_price_cents: int
        }
        class OrderStatus {
            <<enumeration>>
            AWAITING_PAYMENT
            PAID
            PAYMENT_FAILED
        }
    }
    ItemRequest *-- OptionChoice
    Order *-- "1..*" OrderItem
    Order --> OrderStatus
    OrderItem *-- SelectedBaseProduct
    OrderItem *-- "*" SelectedExtra
    OrderItem *-- "*" SelectedSauce
    OrderItem *-- "0..1" SelectedBeverage
```

- **Ce que le client demande** (`ItemRequest`, `OptionChoice`) ne contient **aucun prix**. Il n'y a donc rien à « croire » : un prix envoyé par le navigateur ne pourrait même pas être lu.
- **Ce que la commande enregistre** (`Selected…`, `OrderItem`, `Order`) contient les mêmes choix, **complétés** par le prix unitaire lu dans le Catalogue au moment de la commande (`unit_price_cents`) : c'est le *snapshot* (section G).
- **`OrderItem` n'a pas d'attribut `quantity`.** Le nombre de produits identiques est `base_product.quantity`, comme demandé. Une seconde quantité créerait une ambiguïté : laquelle multiplie le prix ?
- **La quantité d'une sauce ou d'un extra est par produit.** « 2 × Chicken Burger avec Mayonnaise × 2 » signifie 2 burgers, chacun avec 2 portions de mayonnaise.
- **`OrderStatus`** est une énumération (`str`, `Enum`) à trois valeurs : `AWAITING_PAYMENT` (commande validée, en attente de paiement), `PAID` et `PAYMENT_FAILED` (résultat annoncé par le Payment Service). Un statut libre en texte laisserait passer des fautes de frappe.
- **`created_at`** est une date avec fuseau horaire (UTC), transmise en ISO 8601 dans le message gRPC.

---

## F. Base de données du Catalogue

### Schéma

```mermaid
erDiagram
    products ||--o{ product_ingredients : "recette"
    products ||--o{ product_sauces : ""
    sauces ||--o{ product_sauces : ""
    products ||--o{ product_extras : ""
    extras ||--o{ product_extras : ""
    products {
        varchar id PK
        varchar name
        enum category "9 valeurs"
        int base_price_cents
        varchar image_url
        varchar description
    }
    product_ingredients {
        varchar product_id PK, FK
        varchar id PK
        varchar name
        int quantity
        varchar unit
        bool removable
        int position "ordre dans la recette"
    }
    sauces {
        varchar id PK
        varchar name
        int quantity
        varchar unit
        int price_cents
        int max_quantity
    }
    extras {
        varchar id PK
        varchar name
        int quantity
        varchar unit
        int price_cents
        int max_quantity
    }
    beverages {
        varchar id PK
        varchar name
        int quantity
        varchar unit
        int price_cents
        int max_quantity
    }
    product_sauces {
        varchar product_id PK, FK
        varchar sauce_id PK, FK
    }
    product_extras {
        varchar product_id PK, FK
        varchar extra_id PK, FK
    }
```

### Pourquoi cette structure ?

- **Les options sont des entités à part entière** (`sauces`, `extras`, `beverages`), contrairement aux ingrédients. La mayonnaise vendue en supplément a **un seul prix**, quel que soit le produit : la stocker une fois évite des prix différents pour la même sauce. Un ingrédient de recette, lui, a une quantité propre à chaque produit (130 g de poulet dans le burger, 120 g dans le wrap) : il reste stocké par produit, comme en version 1.
- **Relations plusieurs-à-plusieurs** pour les options autorisées : un produit propose plusieurs sauces, et une sauce est proposée avec plusieurs produits. D'où les **tables d'association** `product_sauces` et `product_extras`, dont la clé primaire composée `(product_id, sauce_id)` interdit les doublons. Côté SQLAlchemy : `relationship(secondary=product_sauces)`.
- **Les boissons n'ont pas de table d'association** : toutes les boissons sont proposées avec tous les produits. Une table `product_beverages` contiendrait 29 × 8 lignes identiques sans rien apporter. Si un jour une boisson devait être réservée à certains produits, on ajouterait cette table sur le modèle de `product_sauces`.
- **Une colonne `position`** a été ajoutée aux ingrédients : sans elle, PostgreSQL ne garantit pas l'ordre des lignes, et la recette pouvait s'afficher « Tomate, Pain, Poulet ». L'ordre est maintenant celui de la recette.
- **Trois tables d'options de même forme** : les colonnes sont déclarées une fois dans un *mixin* SQLAlchemy (`OptionColumns`), réutilisé par `SauceRow`, `ExtraRow` et `BeverageRow`.

### Faire évoluer une base existante sans perte

En version 1, `seed.py` faisait `create_all()` puis `session.merge()` à chaque démarrage. Ce n'est plus acceptable :

- `create_all()` **ne modifie jamais une table existante**. La colonne `position` ou les nouvelles valeurs de l'énumération `category` n'auraient jamais été ajoutées à une base de la version 1.
- `merge()` **réécrit** les produits à chaque démarrage : un prix modifié en base par un gérant serait silencieusement remis à sa valeur d'origine.

Solution retenue, en deux parties :

**1. Les migrations Alembic** pour le **schéma** : chaque évolution est un fichier numéroté, appliqué une seule fois. Alembic note dans la table `alembic_version` où en est la base.

| Migration | Contenu |
|---|---|
| `0001_initial_schema` | Le schéma de la version 1 (`products`, `product_ingredients`) |
| `0002_customization_options` | Nouvelles catégories (`ALTER TYPE category ADD VALUE IF NOT EXISTS`), colonne `position` (valeur par défaut 0), tables `sauces`, `extras`, `beverages`, `product_sauces`, `product_extras` |
| `0003_order_existing_recipes` | Migration de **données** : renseigne `position` pour les 9 produits de la version 1, dont les ingrédients avaient tous 0 |

Au démarrage, `upgrade_schema()` gère les trois situations possibles :

| Situation | Action |
|---|---|
| Base vide | Applique 0001 → 0002 → 0003 |
| Base créée par la version 1 (tables présentes, mais pas `alembic_version`) | Note qu'elle est déjà en 0001 (`alembic stamp 0001`), puis applique 0002 et 0003 : **aucune donnée n'est supprimée** |
| Base à jour | Ne fait rien |

**2. Un seed qui ne fait qu'ajouter** : `insert_missing_data()` insère les options, produits et associations **absents**, et ne modifie **jamais** une ligne existante. Redémarrer le service n'écrase donc plus rien (deux tests le vérifient).

Ces deux cas ont été testés réellement : la base de la version 1 du poste de développement a été migrée (stamp 0001, puis 0002 et 0003), et une base neuve temporaire a été créée de zéro puis supprimée. Enfin, `alembic check` confirme que les modèles SQLAlchemy et les migrations décrivent exactement le même schéma.

---

## G. L'Order Service

### Base de données

```mermaid
erDiagram
    orders ||--|{ order_items : "contient"
    order_items ||--o{ order_item_removed_ingredients : ""
    order_items ||--o{ order_item_extras : ""
    order_items ||--o{ order_item_sauces : ""
    order_items ||--o| order_item_beverages : ""
    orders {
        varchar id PK "UUID"
        varchar status "AWAITING_PAYMENT"
        int total_price_cents
        timestamptz created_at
    }
    order_items {
        varchar id PK "UUID"
        varchar order_id FK
        int position
        varchar base_product_id "référence logique"
        int quantity "produits identiques"
        int unit_price_cents "snapshot"
        int total_price_cents
    }
    order_item_removed_ingredients {
        varchar order_item_id PK, FK
        varchar ingredient_id PK "référence logique"
    }
    order_item_extras {
        varchar order_item_id PK, FK
        varchar extra_id PK "référence logique"
        int quantity
        int unit_price_cents "snapshot"
    }
    order_item_sauces {
        varchar order_item_id PK, FK
        varchar sauce_id PK "référence logique"
        int quantity
        int unit_price_cents "snapshot"
    }
    order_item_beverages {
        varchar order_item_id PK, FK
        varchar beverage_id "référence logique"
        int quantity
        int unit_price_cents "snapshot"
    }
```

- **`SelectedBaseProduct` est stocké « à plat » dans `order_items`** : c'est une relation 1-1 avec la ligne, une table de plus n'apporterait qu'une jointure.
- **Clés primaires composées** `(order_item_id, extra_id)` : une même option ne peut apparaître qu'une fois par ligne, et sa `quantity` dit combien de portions.
- **`order_item_beverages` a pour clé primaire `order_item_id` seul** : la base elle-même garantit **au plus une boisson** par ligne.
- **Les clés étrangères n'existent qu'à l'intérieur de la base des commandes** (`order_items.order_id → orders.id`, etc.). Les colonnes `base_product_id`, `extra_id`, `sauce_id`, `beverage_id` et `ingredient_id` sont des **références logiques** vers le Catalogue, qui vit dans une autre base (section B).
- **Identifiants UUID** générés par le service : non devinables (on ne peut pas parcourir les commandes des autres en essayant `1`, `2`, `3`…).
- **`position`** conserve l'ordre des lignes tel que le client les a composées.
- Le schéma est créé par une migration Alembic (`0001_orders`), comme pour le Catalogue, pour pouvoir évoluer de la même manière.

### Le snapshot des prix

**Problème.** Si une commande ne stockait que des identifiants (`chicken-burger`, `mayonnaise`), il faudrait relire les prix dans le Catalogue pour l'afficher. Le jour où la mayonnaise passe de 0,30 € à 0,50 €, **toutes les anciennes commandes changeraient de montant**, ce qui est faux pour un ticket de caisse ou une comptabilité.

**Solution.** Au moment de `CreateOrder`, l'Order Service :

1. demande le produit et ses options au Catalogue (`GetProduct`, gRPC) ;
2. **copie** le prix unitaire de chaque élément (`unit_price_cents`) dans la commande ;
3. ne relit **plus jamais** le Catalogue pour cette commande.

**Vérification réelle**, avec les vrais services :

| Étape | Résultat obtenu |
|---|---|
| Commande 1 : Chicken Burger + Mayonnaise × 2 | Mayonnaise à 30 c, total 910 c (850 + 2 × 30) |
| Prix de la mayonnaise passé à 50 c dans `catalog-db` | — |
| Commande 2, identique | Mayonnaise à 50 c, total 950 c |
| Relecture de la commande 1 (`GetOrder`) | **Toujours** 30 c et 910 c |
| Prix remis à 30 c | — |

Le même scénario est automatisé dans `test_historical_prices_survive_a_catalogue_price_change`.

### Règles de validation

Toutes les règles sont dans `order_service.py`, dans de petites fonctions lisibles. Une commande invalide est **refusée en entier**, avec un message en français qui explique pourquoi.

| Règle | Exemple refusé |
|---|---|
| La commande contient au moins un produit | Commande vide |
| Le produit existe dans le Catalogue | `base_product_id = "sushi"` |
| 1 à 20 produits identiques par ligne | quantité 0, −1 ou 21 |
| Un ingrédient retiré appartient à la recette | retirer `pepperoni` d'un Chicken Burger |
| Un ingrédient retiré est retirable | retirer le pain : « L'ingrédient « Pain burger » ne peut pas être retiré. » |
| Pas d'ingrédient retiré deux fois | `["tomato", "tomato"]` |
| Une sauce ou un extra est **autorisé pour ce produit** | mayonnaise sur un brownie |
| La boisson existe | `beverage = "wine"` |
| Au moins 1 portion, et au plus `max_quantity` portions | bacon × 3 (maximum 2) |
| Une option n'apparaît qu'une fois par ligne | mayonnaise × 1 puis mayonnaise × 2 dans la même ligne |

Les règles « produit existant », « option autorisée » et « portions maximales » reposent sur la réponse de `GetProduct` : l'Order Service ne duplique **aucune** donnée du Catalogue, il la demande. Le Catalogue reste la seule source de vérité.

Les contrôles de forme (quantités positives, limite de 20) sont faits par **Pydantic** (`Field(gt=0, le=20)`) ; les contrôles métier par `InvalidOrderError`. Le serveur gRPC traduit les deux en `INVALID_ARGUMENT`.

### Calcul des prix

```
prix unitaire  = prix de base
               + Σ (portions de l'extra × prix de l'extra)
               + Σ (portions de la sauce × prix de la sauce)
               + (quantité de boisson × prix de la boisson)
total de ligne = prix unitaire × nombre de produits identiques
total commande = Σ totaux de ligne
```

Exemple : 2 × Chicken Burger, Cheddar × 2, Mayonnaise × 2, 1 Cola, tomate retirée :
`850 + 2 × 100 + 2 × 30 + 1 × 250 = 1 360 c` par burger, soit **2 × 1 360 = 2 720 c = 27,20 €**.

- **Retirer un ingrédient ne baisse pas le prix** (règle métier demandée, testée).
- Tous les calculs se font **en centimes entiers** : aucune erreur d'arrondi.
- Le navigateur affiche un **total estimé**, calculé avec la même formule (`pricing.ts`) pour le confort de l'utilisateur. Ce total n'est **jamais envoyé** : le montant qui fait foi est celui de l'Order Service, affiché sur la page de confirmation.

### Une seule transaction

Une commande est construite et validée **entièrement en mémoire** (tous les appels au Catalogue, toutes les règles, tous les prix), puis enregistrée en **un seul `commit`** : la commande et toutes ses lignes, ou rien. Si la troisième ligne est invalide, aucune des deux premières n'est enregistrée (`test_an_invalid_line_rejects_the_whole_order`). Les relations SQLAlchemy en cascade (`cascade="all, delete-orphan"`) insèrent les lignes filles avec la commande.

Petite optimisation sans complexité : si une commande contient 3 lignes du même produit, le Catalogue n'est appelé **qu'une fois** pour ce produit.

---

## H. Communication gRPC

### Faire évoluer `catalog.proto` sans casser les clients

Le contrat a été **étendu**, jamais modifié :

- nouvelles valeurs d'énumération `FRENCH_TACOS = 4` … `DESSERT = 9` ;
- nouveaux messages `Sauce`, `Extra`, `Beverage` (mêmes champs que `CustomizationOption`) ;
- nouvelle méthode `GetProduct`.

Aucun numéro de champ existant n'a changé. C'est la règle de compatibilité de Protocol Buffers : un ancien client continue de fonctionner, il ignore simplement ce qu'il ne connaît pas.

```protobuf
service CatalogService {
  rpc ListCategories(ListCategoriesRequest) returns (ListCategoriesResponse);
  rpc ListProductsByCategory(ListProductsByCategoryRequest) returns (ListProductsByCategoryResponse);
  rpc GetProduct(GetProductRequest) returns (GetProductResponse);   // nouveau
}

message GetProductResponse {
  Product product = 1;            // avec sa recette (ingrédients, removable)
  repeated Sauce sauces = 2;      // sauces autorisées pour CE produit
  repeated Extra extras = 3;      // extras autorisés pour CE produit
  repeated Beverage beverages = 4;
}
```

`GetProduct` sert **deux clients** : la page de personnalisation (via Envoy) et l'Order Service (en direct). Une seule méthode, une seule vérité.

### Le contrat `order.proto`

```protobuf
service OrderService {
  rpc CreateOrder(CreateOrderRequest) returns (CreateOrderResponse);
  rpc GetOrder(GetOrderRequest) returns (GetOrderResponse);
}

message OrderItemRequest {          // ce que le navigateur envoie : AUCUN prix
  string base_product_id = 1;
  int32 quantity = 2;
  repeated string removed_ingredient_ids = 3;
  repeated OptionChoice extras = 4;
  repeated OptionChoice sauces = 5;
  OptionChoice beverage = 6;        // facultatif
}
```

La réponse renvoie l'`Order` complet : lignes, prix figés, total, statut, date. Le contrat de requête ne contient **aucun champ de prix** : c'est la protection la plus simple contre un navigateur malveillant.

### Codes d'erreur

| Situation | Code gRPC | Ce que voit l'utilisateur |
|---|---|---|
| Commande invalide (règle métier ou quantité) | `INVALID_ARGUMENT` | Le message du serveur, ex. « L'ingrédient « Pain burger » ne peut pas être retiré. » |
| Produit ou commande inconnu | `NOT_FOUND` | « Ce produit n'existe pas. » / « Cette commande n'existe pas. » |
| Catalog Service ou base indisponible | `UNAVAILABLE` | « Commande impossible pour le moment : un service FoodRush ne répond pas… » |

Détail technique : gRPC transporte le message d'erreur dans un en-tête HTTP, **encodé en pourcentages** (`é` devient `%C3%A9`). `orderApi.ts` le décode avant de l'afficher.

### Envoy : une seule porte d'entrée, deux services

Le navigateur n'appelle qu'une adresse (`localhost:8080`). Envoy choisit le service à partir de l'URL, qui contient le nom du service gRPC :

| Préfixe de l'URL | Destination |
|---|---|
| `/catalog.CatalogService/` | `catalog-service:50051` |
| `/order.OrderService/` | `order-service:50052` |

Rappel du rôle d'Envoy : un navigateur ne peut pas parler gRPC natif (HTTP/2 et *trailers* inaccessibles à JavaScript). Il parle **gRPC-Web**, qu'Envoy traduit en gRPC natif. Il gère aussi le **CORS** (la page vient de `localhost:5173`).

**L'Order Service n'a pas besoin d'Envoy pour appeler le Catalogue** : entre deux programmes Python, gRPC natif fonctionne directement. Il se connecte à `catalog-service:50051` (variable `CATALOG_GRPC_ADDRESS`), le nom du service Docker servant de nom d'hôte.

### Flux 1 : afficher la personnalisation

```mermaid
sequenceDiagram
    participant R as React (CustomizePage)
    participant E as Envoy :8080
    participant C as Catalog Service
    participant DB as catalog-db

    R->>E: POST /catalog.CatalogService/GetProduct (gRPC-Web, "chicken-burger")
    E->>C: GetProduct (gRPC, HTTP/2)
    C->>DB: produit + recette + sauces/extras autorisés + boissons
    DB-->>C: lignes
    C-->>E: GetProductResponse
    E-->>R: réponse gRPC-Web
    Note over R: 6 étapes, choix gardés dans l'état React
```

### Flux 2 : valider la commande

```mermaid
sequenceDiagram
    participant R as React (CartPage)
    participant E as Envoy :8080
    participant O as Order Service
    participant C as Catalog Service
    participant ODB as order-db

    R->>E: POST /order.OrderService/CreateOrder<br/>(identifiants + quantités, aucun prix)
    E->>O: CreateOrder (gRPC)
    loop pour chaque produit différent
        O->>C: GetProduct(id) (gRPC natif, catalog-service:50051)
        C-->>O: produit, recette, options autorisées, prix actuels
    end
    O->>O: valider les choix, calculer les prix, figer les prix (snapshot)
    alt commande invalide
        O-->>R: INVALID_ARGUMENT + message
    else commande valide
        O->>ODB: INSERT commande + lignes (une transaction)
        O-->>E: CreateOrderResponse (Order avec prix)
        E-->>R: réponse gRPC-Web
        R->>R: vider le panier, ouvrir /commandes/{id}
    end
```

---

## I. Le parcours dans le navigateur

| Route | Page |
|---|---|
| `/` | Les 9 catégories |
| `/categories/:category` | Les produits d'une catégorie ; chaque carte « Personnaliser → » |
| `/produits/:productId` | La personnalisation en 6 étapes (`?edit=<ligne>` pour modifier une ligne de la commande) |
| `/commande` | La commande en cours (étape 7) |
| `/commandes/:orderId` | La confirmation, relue sur le serveur avec `GetOrder` |

### Les étapes

1. **Produit** : photo, description, recette avec les quantités.
2. **Ingrédients** : une case à cocher par ingrédient ; les ingrédients non retirables sont affichés mais **désactivés**. Le prix ne baisse pas.
3. **Extras** : plusieurs extras, chacun avec un compteur de portions (« Cheddar · 30 g · 1,00 € »). Le bouton « + » se désactive à `max_quantity`.
4. **Sauces** : même principe (par exemple Mayonnaise × 2 et Sauce algérienne × 1).
5. **Boisson** : facultative (« Sans boisson » par défaut), avec une quantité.
6. **Récapitulatif** : nombre de produits identiques (1 à 20), détail ligne par ligne (base, chaque extra, chaque sauce, boisson, ingrédients retirés), prix unitaire et total.

Une barre d'étapes cliquable permet de **revenir à n'importe quelle étape sans perdre les choix**, car ils vivent dans l'état de la page (`useState`), pas dans l'étape affichée. Le prix courant (« Votre produit ») est mis à jour en direct.

7. **Ma commande** : la liste des produits personnalisés, chacun avec son détail de prix, un bouton **Modifier** (qui rouvre la personnalisation au récapitulatif avec les choix de la ligne) et un bouton **Retirer** ; le total estimé ; le bouton **Valider la commande**. Le lien « Ma commande » de l'en-tête affiche en permanence le nombre de produits.

### Décisions frontend

- **La commande en cours est gardée côté navigateur** (contexte React + `localStorage`) : elle n'existe pas encore pour le serveur tant qu'elle n'est pas validée, et un rechargement de page ne la perd pas. Une seule clé `localStorage`, pas de bibliothèque de gestion d'état.
- **Ce qui est envoyé est construit par une seule fonction**, `toOrderItemRequest` : des identifiants et des quantités, rien d'autre.
- **Données réelles uniquement** : chaque option, prix et portion vient de `GetProduct`.
- **Même design** que la version 1 (couleurs, cartes, typographie), avec des composants réutilisés : `QuantityStepper` sert aux extras, sauces, boisson et quantité de produits. Mise en page responsive : sur mobile, la barre d'étapes devient une rangée de pastilles.
- **Accessibilité** : les compteurs ont des libellés (« Plus : Cheddar »), les ingrédients non retirables sont de vraies cases désactivées.

---

## J. Docker Compose

| Conteneur | Image | Ports (hôte) | Rôle |
|---|---|---|---|
| `catalog-db` | postgres:17-alpine | 5432 | Base du Catalogue |
| `catalog-service` | build local | 8000, 50051 | Catalog Service |
| `order-db` | postgres:17-alpine | **5433** | Base des commandes |
| `order-service` | build local | **8001, 50052** | Order Service |
| `envoy` | envoyproxy/envoy:v1.34 | 8080, 9901 | Proxy gRPC-Web |

Changements par rapport à la version 1, et pourquoi :

- **`postgres` est renommé `catalog-db`** : avec deux bases, « postgres » ne disait plus laquelle. Le **volume** `postgres-data` est **conservé** sous son ancien nom : les données de la version 1 sont gardées (puis migrées par Alembic). Après la mise à jour, `docker compose up -d --build --remove-orphans` supprime l'ancien conteneur `postgres`.
- **`order-db`** est un second conteneur PostgreSQL avec son propre volume, son propre utilisateur et son propre mot de passe. Le port hôte est 5433 car 5432 est déjà pris.
- **Variables renommées** dans `.env` : `CATALOG_DB_USER/PASSWORD/NAME` et `ORDER_DB_USER/PASSWORD/NAME` (modèle dans `.env.example`, aucun mot de passe dans le code). La syntaxe `${VAR:?message}` arrête Docker Compose avec un message clair si `.env` manque.
- **`order-service`** attend que `order-db` soit **prête** (*healthcheck*) et que `catalog-service` soit démarré. Si le Catalogue est momentanément indisponible, une commande échoue proprement avec `UNAVAILABLE` ; elle n'est pas enregistrée à moitié.
- Les services se trouvent par **nom de service Docker** (`catalog-service:50051`, `order-db:5432`), jamais par adresse IP.

---

## K. Tests

### Tests automatisés

Depuis le dossier `infrastructure` (conteneurs démarrés) :

```powershell
docker compose exec catalog-service pytest -v
docker compose exec order-service pytest -v
docker compose exec catalog-service alembic check
docker compose exec order-service alembic check
```

**Catalog Service (27 tests)**

| Fichier | Ce qui est vérifié |
|---|---|
| `test_schemas.py` (7) | `Category` est une énumération de chaînes ; prix négatif et catégorie inconnue refusés ; un extra décrit une portion standard (30 g de cheddar) ; unité inconnue et prix d'option négatif refusés |
| `test_catalog_service.py` (15) | Burger renvoie les 4 burgers ; **chacune des 9 catégories** renvoie au moins 3 produits, uniquement les siens ; `GetProduct` renvoie la recette **dans l'ordre**, les sauces et extras autorisés et les 8 boissons ; les options dépendent du produit (pas de sauce chocolat sur un burger, pas de jambon sur la pizza végétarienne) ; produit inconnu → `None` ; relancer le seed ne crée aucun doublon (comptage de chaque table) ; le seed **n'écrase jamais** un prix modifié |
| `test_grpc.py` (5) | Vrai client gRPC : 9 catégories ; pizzas ; catégorie absente → `INVALID_ARGUMENT` ; `GetProduct` d'un tacos avec ses options ; produit inconnu → `NOT_FOUND` |

**Order Service (24 tests)**

| Fichier | Ce qui est vérifié |
|---|---|
| `test_order_rules.py` (14) | Avec un **faux catalogue** en mémoire : prix d'un burger entièrement personnalisé ; retirer un ingrédient ne baisse pas le prix ; refus : ingrédient non retirable, ingrédient d'une autre recette, ingrédient retiré deux fois, option non proposée pour ce produit, sauce du burger sur le brownie, portions au-delà du maximum, même option deux fois, produit inconnu et boisson inconnue, quantités 0, −1 et 21, sauce à 0 portion |
| `test_orders_db.py` (5) | Avec la **vraie** base `order-db` : une commande de plusieurs produits personnalisés est enregistrée puis relue à l'identique ; les prix historiques survivent à un changement de prix du Catalogue ; une ligne invalide fait refuser **toute** la commande (rien n'est enregistré) ; commande vide refusée ; commande inconnue → `None` |
| `test_grpc.py` (5) | De bout en bout en gRPC, avec le **vrai** Catalog Service : l'Order Service lit le Catalogue ; création puis relecture d'une commande dont les prix attendus sont lus dans le vrai Catalogue ; retirer le pain → `INVALID_ARGUMENT` ; quantité 0 → `INVALID_ARGUMENT` ; commande inconnue → `NOT_FOUND` |

Le faux catalogue (`tests/conftest.py`) est **injecté** dans `OrderService(session, catalog)` : les règles métier se testent sans réseau, et le même code tourne en production avec le vrai `CatalogClient`. Les commandes créées par les tests sont supprimées à la fin de chaque test.

**Résultats obtenus** (dernière exécution, après toutes les modifications) :

```
catalog-service : 27 passed in 1.05s
order-service   : 24 passed in 0.44s
alembic check (les deux services) : No new upgrade operations detected.
```

Frontend : `npm run build` (compilation TypeScript + Vite) et `npm run lint` (oxlint) se terminent sans erreur.

### Parcours navigateur automatisé

Le parcours complet a été joué dans un vrai navigateur (Microsoft Edge sans interface, piloté par Playwright), contre les vrais services Docker. Constats :

| Vérification | Résultat |
|---|---|
| Accueil | 9 catégories affichées |
| Étape Ingrédients du Chicken Burger | « Pain burger » visible mais non cochable |
| Étape Extras | le « + » du bacon se désactive à 2 portions (son maximum) |
| Récapitulatif | 15,60 € par produit, 31,20 € pour 2 produits identiques |
| Retour à une étape précédente | les choix sont conservés |
| Commande | ajout de plusieurs produits ; un produit retiré ; un autre modifié (quantité passée à 3) |
| Total | 55,30 € estimé, compteur d'en-tête à 4 |
| Validation | page de confirmation : 55,30 € **calculés par le serveur**, statut « En attente de paiement » ; panier vidé |
| Console du navigateur | aucune erreur |
| Affichage mobile | barre d'étapes en pastilles, mise en page sur une colonne |

### Vérifications de robustesse (réalisées)

| Scénario | Résultat |
|---|---|
| Panier falsifié dans `localStorage` : pain retiré et prix mis à 0,01 € | Commande **refusée** ; la page affiche « L'ingrédient « Pain burger » ne peut pas être retiré. » Le faux prix n'a jamais été envoyé |
| Changement de prix dans le Catalogue après une commande | La commande existante garde son prix (section G) |
| Catalog Service arrêté pendant une validation | Message « un service FoodRush ne répond pas », rien n'est enregistré ; l'Order Service journalise « Catalog Service injoignable » |
| Base de la version 1 | Migrée sans perte (stamp 0001 puis 0002, 0003) |
| Base neuve | Créée de zéro par les migrations : 29 produits, recettes dans l'ordre |

### Vérifier soi-même

```powershell
cd infrastructure

# Le catalogue vient bien de PostgreSQL : changer un prix, recharger la page Burgers
docker compose exec catalog-db psql -U foodrush -d foodrush -c "UPDATE products SET base_price_cents = 1990 WHERE id = 'beef-burger';"
# ... puis remettre le prix d'origine (le seed ne réécrit plus les données existantes)
docker compose exec catalog-db psql -U foodrush -d foodrush -c "UPDATE products SET base_price_cents = 950 WHERE id = 'beef-burger';"

# Les commandes enregistrées, avec leurs prix figés
docker compose exec order-db psql -U foodrush_orders -d orders -c "SELECT id, status, total_price_cents, created_at FROM orders ORDER BY created_at DESC LIMIT 5;"
docker compose exec order-db psql -U foodrush_orders -d orders -c "SELECT order_item_id, sauce_id, quantity, unit_price_cents FROM order_item_sauces;"

# Appels gRPC en ligne de commande (sans navigateur ni Envoy)
docker compose exec catalog-service python -m app.grpc_client chicken-burger
docker compose exec catalog-service python -m app.grpc_client DESSERT

# Suivre les appels en direct (Envoy, Order, Catalog)
docker compose logs -f envoy order-service catalog-service
```

(Adapter `-U` et `-d` si vous avez changé les noms dans `.env`.)

Dans le navigateur, F12 → **Réseau** : la validation d'une commande produit un `POST http://localhost:8080/order.OrderService/CreateOrder` (`application/grpc-web+proto`). Les appels de l'Order Service vers le Catalogue n'y apparaissent pas : ils se font **entre conteneurs**, et sont visibles dans les logs du Catalog Service.

> En mode développement, chaque appel de chargement apparaît **deux fois** : c'est le `StrictMode` de React, qui exécute volontairement les effets deux fois. Cela n'arrive pas dans la version de production.

---

## L. Captures d'écran

Déposez vos captures dans `docs/captures/` avec les noms indiqués, puis **retirez les balises `<!--` et `-->`** autour de la ligne d'image correspondante pour l'afficher. La liste complète est dans [captures/README.md](captures/README.md).

### Version 1

1. **Page d'accueil** (http://localhost:5173, plein écran) : `01-accueil.png`
   <!-- ![Page d'accueil de FoodRush](captures/01-accueil.png) -->
2. **Catalogue des burgers** : `02-burgers.png`
   <!-- ![Catalogue des burgers](captures/02-burgers.png) -->
3. **Catalogue des pizzas** : `03-pizzas.png`
   <!-- ![Catalogue des pizzas](captures/03-pizzas.png) -->
4. **Données dans PostgreSQL** : `04-postgresql.png`, résultat de
   `docker compose exec catalog-db psql -U foodrush -d foodrush -c "SELECT id, name, category, base_price_cents FROM products ORDER BY category;"`
   <!-- ![Produits dans PostgreSQL](captures/04-postgresql.png) -->
5. **Communication gRPC** : `05-grpc.png`, logs `docker compose logs -f catalog-service envoy` ou onglet Réseau (requête `ListProductsByCategory`, statut 200, `application/grpc-web+proto`)
   <!-- ![Communication gRPC réussie](captures/05-grpc.png) -->
6. **Conteneurs Docker** : `06-docker.png`, `docker compose ps` avec les **5** conteneurs à l'état *Up*
   <!-- ![Conteneurs Docker](captures/06-docker.png) -->

### Version 2

7. **Personnalisation, étape Extras** (Chicken Burger, quelques portions choisies) : `07-personnalisation.png`
   <!-- ![Personnalisation d'un produit](captures/07-personnalisation.png) -->
8. **Récapitulatif** avec la quantité et le détail des prix : `08-recapitulatif.png`
   <!-- ![Récapitulatif](captures/08-recapitulatif.png) -->
9. **Ma commande** avec plusieurs produits : `09-commande.png`
   <!-- ![Commande en cours](captures/09-commande.png) -->
10. **Confirmation** de la commande : `10-confirmation.png`
    <!-- ![Confirmation de commande](captures/10-confirmation.png) -->
11. **Commande enregistrée dans order-db** : `11-order-db.png`, résultat de
    `docker compose exec order-db psql -U foodrush_orders -d orders -c "SELECT id, status, total_price_cents FROM orders;"`
    <!-- ![Commandes dans PostgreSQL](captures/11-order-db.png) -->
12. **Commande refusée** (message d'erreur affiché) : `12-commande-refusee.png`
    <!-- ![Commande refusée](captures/12-commande-refusee.png) -->

### Admin Service

13. **Produits vendus** (http://localhost:5173/admin, tri « Les plus vendus ») : `13-admin-produits.png`
    <!-- ![Produits vendus](captures/13-admin-produits.png) -->
14. **Histogramme de rentabilité**, toute la carte, tri par bénéfice : `14-admin-rentabilite.png`
    <!-- ![Histogramme ventes, dépenses, bénéfice](captures/14-admin-rentabilite.png) -->
15. **Ventes dans admin-db** : `15-admin-db.png`, résultat de
    `docker compose exec admin-db psql -U foodrush_admin -d admin -c "SELECT product_id, sum(quantity), sum(revenue_cents), sum(cost_cents) FROM sale_lines GROUP BY product_id;"`
    <!-- ![Ventes dans PostgreSQL](captures/15-admin-db.png) -->

### Paiement et événements Redis

16. **Page de paiement** avec la carte de test `4242 4242 4242 4242` : `16-paiement.png`
    <!-- ![Page de paiement](captures/16-paiement.png) -->
17. **Paiement refusé** (carte `4000 0000 0000 0002`) : `17-paiement-refuse.png`
    <!-- ![Paiement refusé](captures/17-paiement-refuse.png) -->
18. **Événements dans Redis** : `18-redis-events.png`, résultat de
    `docker compose exec redis sh -c 'REDISCLI_AUTH=$REDIS_PASSWORD redis-cli XRANGE payments.events - + COUNT 5'`
    <!-- ![Événements Redis](captures/18-redis-events.png) -->

### Kubernetes, Istio et sécurité

19. **Pods du cluster** : `19-k8s-pods.png`, `kubectl get pods -n foodrush` (tous en `2/2 Running` : conteneur + sidecar Istio)
    <!-- ![Pods Kubernetes](captures/19-k8s-pods.png) -->
20. **Deployments, StatefulSets et Services** : `20-k8s-resources.png`, `kubectl get deploy,sts,svc -n foodrush`
    <!-- ![Ressources Kubernetes](captures/20-k8s-resources.png) -->
21. **Site ouvert via la Gateway Istio** (http://localhost:8088 après le `port-forward`) : `21-istio-gateway.png`
    <!-- ![Site via la Gateway Istio](captures/21-istio-gateway.png) -->
22. **mTLS STRICT et NetworkPolicies** : `22-securite.png`, `kubectl get peerauthentication,networkpolicy -n foodrush`
    <!-- ![mTLS et NetworkPolicies](captures/22-securite.png) -->
23. **Accès refusé** par une NetworkPolicy (commande du test Q.4) : `23-acces-refuse.png`
    <!-- ![Accès refusé](captures/23-acces-refuse.png) -->
24. **RBAC** : `24-rbac.png`, les commandes `kubectl auth can-i` de la section Q.1
    <!-- ![RBAC](captures/24-rbac.png) -->
25. **Images sur Docker Hub** (page du dépôt, avec les tags versionnés) : `25-docker-hub.png`
    <!-- ![Images sur Docker Hub](captures/25-docker-hub.png) -->
26. **Docker Hub sécurisé** : `26-docker-hub-securite.png`, page *Account settings > Security* avec la double authentification activée et le jeton d'accès
    <!-- ![Sécurité Docker Hub](captures/26-docker-hub-securite.png) -->
27. **Scan de vulnérabilités** des images (Docker Scout ou Trivy, section Q.6) : `27-scan-images.png`
    <!-- ![Scan des images](captures/27-scan-images.png) -->

---

## M. Limites et perspectives

### Limites connues de la version 2

| Limite | Explication |
|---|---|
| Pas de compte client ni d'authentification | Hors périmètre demandé. Les commandes n'appartiennent à personne : quiconque connaît l'UUID d'une commande peut la relire |
| Les noms ne sont pas figés dans la commande | Seuls les **prix** sont copiés. La page de confirmation affiche les noms **actuels** du Catalogue ; un produit renommé apparaîtrait sous son nouveau nom dans une ancienne commande. Évolution simple : ajouter une colonne `name` aux tables de commande |
| Le panier peut afficher un prix périmé | Le panier garde les données du Catalogue au moment de l'ajout. Si un prix change entre-temps, le total **estimé** est faux, mais le total **réel** (serveur) est juste |
| Le seed recrée une association supprimée à la main | Le seed ajoute tout ce qui manque. Retirer durablement une sauce d'un produit demande aussi de la retirer de `demo_data.py` |
| Migrations sans retour arrière | Les fonctions `downgrade()` ne sont pas écrites : on ne revient pas à un schéma précédent automatiquement |
| Boissons communes à tous les produits | Pas de restriction par produit (section F) ; ajouter `product_beverages` le permettrait |
| gRPC sans chiffrement sous Docker Compose | En local, les appels entre services ne sont pas en TLS. Sur Kubernetes, Istio chiffre tous les échanges en mTLS (section Q) |
| Tests d'intégration sur la vraie base | Les tests de l'Order Service écrivent dans `order-db` (puis nettoient). Une base de test dédiée serait plus propre |
| `ListCategories` lit l'énumération | Une catégorie existe même si elle n'a aucun produit |
| Images servies par le frontend | Les photos sont dans `frontend/public` ; le Catalogue ne stocke que leur chemin |
| Correctif d'import dans le code généré | `generated/__init__.py` ajoute son dossier au `sys.path`, car le code Python produit par `protoc` utilise des imports absolus |

### Perspectives

| Prochaine étape | Idée |
|---|---|
| **Comptes clients** | Rattacher une commande à un client authentifié ; `ListMyOrders` |
| **Menus (formules)** | Un produit + une boisson + un accompagnement à prix réduit ; le calcul resterait dans l'Order Service |
| **Figer les noms** | Copier aussi les noms dans la commande, pour un ticket fidèle même si la carte change |
| **Communication asynchrone** | *Réalisé depuis* : événements Redis Streams entre Order, Payment et Admin (section O). Prochaine étape : un service « cuisine » abonné à `order.paid` |

---

## N. L'Admin Service

### Le besoin

Le restaurateur veut deux vues, réunies dans l'espace administration (`/admin`) :

| Page | Contenu |
|---|---|
| **Produits** (`/admin`) | Tous les produits avec leur photo, comme dans le Catalogue, et en haut à gauche le **nombre d'unités vendues**. Tri : les plus vendus, ordre alphabétique, les plus chers, les moins chers |
| **Rentabilité** (`/admin/rentabilite`) | Un histogramme vertical : pour chaque produit, une barre **ventes**, une barre **dépenses** et une barre **bénéfice**. Toute la carte ou une seule catégorie (pizzas, burgers…). Tri : bénéfice, ventes ou marge en % |

### Pourquoi un microservice de plus

Les chiffres de vente sont un **domaine** à part : ils mélangent la carte (Catalogue), les commandes (Order) et les paiements (Payment), et ajoutent une donnée que personne d'autre n'a, le **coût de revient**. Les mettre dans l'Order Service l'aurait rendu responsable de la comptabilité ; les calculer dans React aurait obligé le navigateur à lire toutes les commandes. L'Admin Service a donc, comme les autres, **sa propre base** (`admin-db`) et son contrat gRPC (`contracts/admin.proto`).

```mermaid
flowchart LR
    R["React<br/>/admin"] -- "gRPC-Web" --> E["Envoy"]
    E -- "/admin.AdminService/*" --> A["Admin Service<br/>gRPC : 50054"]
    A -- "ListCategories<br/>ListProductsByCategory" --> C["Catalog Service"]
    A -- "GetOrder" --> O["Order Service"]
    P["Payment Service"] -- "order.paid" --> RS[("Redis<br/>payments.events")]
    RS -- "groupe admin-service" --> A
    A -- SQL --> AD[("admin-db")]
```

### Comment une vente est comptée

```mermaid
sequenceDiagram
    participant P as Payment Service
    participant R as Redis (payments.events)
    participant A as Admin Service
    participant O as Order Service
    participant D as admin-db
    P->>R: order.paid (order_id)
    R->>A: événement (groupe admin-service)
    A->>D: commande déjà enregistrée ?
    alt déjà enregistrée
        A->>R: XACK (rien d'autre)
    else nouvelle
        A->>O: GetOrder(order_id) en gRPC
        O-->>A: lignes et prix figés
        A->>D: sold_orders + sale_lines (une transaction)
        A->>R: XACK
    end
```

Décisions, et pourquoi :

- **Événements plutôt qu'interroger l'Order Service à chaque affichage.** La page ne dépend que de `admin-db` et du Catalogue : elle s'affiche même si l'Order Service est arrêté, et elle ne relit pas toutes les commandes à chaque visite. C'est un *read model* : une copie des données organisée pour la lecture.
- **Un consumer group à lui (`admin-service`).** Dans Redis Streams, chaque groupe reçoit **tous** les événements. L'Admin Service s'est ajouté sans modifier l'Order Service ni le Payment Service, qui ne savent même pas qu'il existe.
- **L'événement ne contient que l'identifiant de la commande**, donc l'Admin Service lit ses lignes avec `GetOrder`. Ajouter les lignes à `order.paid` aurait obligé le Payment Service à connaître le contenu des commandes, ce qui n'est pas son rôle.
- **Seul `order.paid` compte.** Une commande en attente ou refusée n'a rapporté aucun argent ; `payment.failed` est confirmé sans rien enregistrer.
- **Historique.** Le groupe est créé avec l'identifiant `0` : à son premier démarrage, l'Admin Service relit les paiements déjà présents dans le stream. Les ventes passées sont donc comptées, dans la limite des 10 000 derniers événements conservés par le stream.
- **Livraison « au moins une fois ».** Un événement peut arriver deux fois (redémarrage avant le `XACK`). La clé primaire `sold_orders.order_id` garantit qu'une commande n'est comptée qu'une fois ; le doublon est reconnu **avant** l'appel gRPC.
- **Pannes.** Si l'Order Service ne répond pas, l'événement n'est **pas** confirmé : il est repris plus tard (`XAUTOCLAIM`), et la vente est enregistrée au retour du service. Une commande inconnue ou un événement illisible part dans `events.dead-letter`, pour ne pas bloquer les suivants.

### Base de données `admin-db`

```mermaid
erDiagram
    unit_costs {
        varchar item_type PK "product, extra, sauce, beverage"
        varchar item_id PK "ex. chicken-burger, cheddar"
        int cost_cents
    }
    sold_orders {
        varchar order_id PK "UUID de la commande (référence logique)"
        timestamptz paid_at
        timestamptz recorded_at
    }
    sale_lines {
        varchar order_id PK, FK
        int position PK
        varchar product_id "indexé"
        int quantity
        int revenue_cents
        int cost_cents
    }
    sold_orders ||--|{ sale_lines : contient
```

- **Les coûts de revient appartiennent à l'Admin Service**, pas au Catalogue : le Catalogue est lu par tous les navigateurs, et un client n'a pas à connaître la marge du restaurant. Ils sont insérés au démarrage depuis `app/cost_data.py`, avec la même règle que le Catalogue : on ajoute ce qui manque, on ne réécrit jamais une valeur existante.
- **Le coût est figé dans la vente** (`sale_lines.cost_cents`), comme le prix est figé dans la commande (section G) : si le prix du cheddar augmente demain, le bénéfice des ventes d'hier ne change pas.
- **`order_id` et `product_id` sont des références logiques** vers les autres services, sans clé étrangère entre bases (section B).

### Les calculs

| Notion | Calcul |
|---|---|
| Unités vendues | Somme des quantités des lignes payées |
| Ventes (chiffre d'affaires) | Total de chaque ligne, **options comprises** (extras, sauces, boisson) |
| Dépenses | (coût du produit + coûts des extras × portions + coûts des sauces × portions + coût de la boisson) × quantité |
| Bénéfice | Ventes − dépenses |
| Marge | Bénéfice ÷ ventes × 100, arrondie à 0,1 ; « — » si rien n'est vendu |

Exemple vérifié par les tests : 2 Chicken Burgers avec 2 portions de cheddar, 2 de mayonnaise et un cola rapportent 27,20 € et coûtent 7,44 €, soit 19,76 € de bénéfice.

- **Les options sont comptées dans les ventes du produit.** Un burger vendu avec bacon et boisson a réellement rapporté ce montant ; sans les options, le chiffre d'affaires de l'histogramme ne correspondrait plus aux paiements reçus.
- **Les coûts de revient sont des hypothèses** (25 à 35 % du prix de vente, ordre de grandeur courant en restauration rapide), pas des prix fournisseurs. Un article sans coût connu, par exemple un produit ajouté au Catalogue plus tard, est estimé à 35 % de son prix (`DEFAULT_COST_RATIO`) : la page reste juste à peu près, au lieu d'afficher une marge de 100 %.
- **Tout est en centimes entiers**, comme dans les autres services. Les montants restent en `int32` dans le contrat : un `int64` deviendrait un `bigint` côté TypeScript, plus lourd à manipuler, et 21 millions d'euros suffisent largement.

### Le contrat `admin.proto`

```proto
service AdminService {
  rpc ListProductStats(ListProductStatsRequest) returns (ListProductStatsResponse);
}

message ListProductStatsRequest {
  catalog.Category category = 1;  // CATEGORY_UNSPECIFIED = toute la carte
  ProductSort sort = 2;           // MOST_SOLD, NAME, PRICE_DESC, PRICE_ASC, MOST_PROFIT, MOST_REVENUE, BEST_MARGIN
}
```

- **Une seule méthode pour les deux pages** : elles affichent la même liste de produits avec leurs chiffres ; seuls le filtre et le tri changent.
- **Le tri est fait par le serveur.** Il est ainsi testé une fois en Python et identique pour tout client. L'ordre alphabétique ignore les accents (« Bánh mì » se range avec les B).
- **`catalog.Category` est réutilisé** (`import "catalog.proto"`) plutôt que recopié : une nouvelle catégorie du Catalogue est comprise par l'Admin Service sans changer son contrat.
- **Erreurs** : tri inconnu → `INVALID_ARGUMENT` ; Catalogue ou `admin-db` indisponible → `UNAVAILABLE`, que la page affiche par un message clair.

### L'histogramme

Le graphique est dessiné en **SVG**, sans bibliothèque : 3 barres verticales par produit, sur un seul axe en euros, ce qui reste simple à écrire et ne grossit pas le frontend.

- **Couleurs** : bleu (ventes), orange (dépenses) et vert (bénéfice), vérifiées avec un outil de contrôle des palettes pour les daltonismes courants. Le contraste de l'orange et du vert avec le fond est un peu faible ; c'est pourquoi les valeurs ne reposent jamais sur la couleur seule.
- **Lisibilité** : une légende, une infobulle au survol **et au clavier** (touche Tab) avec les trois montants et la marge, une **vue tableau** sous le graphique, et un défilement horizontal quand toute la carte est affichée (29 produits).
- **Pendant un changement de filtre**, l'ancien graphique reste affiché en grisé jusqu'à l'arrivée des nouveaux chiffres, au lieu de clignoter.

### Docker et Kubernetes

Comme pour les autres services :

| Élément | Fichier |
|---|---|
| Conteneurs `admin-db` (port hôte 5435) et `admin-service` (8003, 50054) | `infrastructure/docker-compose.yml` |
| Route `/admin.AdminService/` vers `admin-service:50054` | `infrastructure/envoy.yaml` |
| StatefulSet `admin-db`, Deployment et Service `admin-service` (non-root, système de fichiers en lecture seule, sondes `/health`) | `k8s/admin-db.yaml`, `k8s/admin-service.yaml` |
| ServiceAccounts sans droit ni jeton | `k8s/rbac.yaml` |
| NetworkPolicy : l'Admin Service n'est joignable que par Envoy, `admin-db` que par l'Admin Service ; l'Admin Service a le droit d'appeler le Catalogue, l'Order Service et Redis | `k8s/network-policies.yaml` |
| Identifiants `ADMIN_DB_*` dans le Secret | `k8s/.env.k8s.example` |

### Tests (exécutés)

`docker compose exec admin-service pytest -v` : **35 tests**.

| Fichier | Ce qui est vérifié |
|---|---|
| `test_admin_rules.py` | Coût d'un burger entièrement personnalisé (7,44 €) ; produit sans option ; article inconnu estimé à 35 % ; marge ; les 7 tris ; produits non vendus en dernier au tri par marge ; tri gRPC inconnu refusé |
| `test_sales_db.py` | Vraie base : ventes et coûts enregistrés ; un événement reçu deux fois compté une fois ; fusion carte + ventes et totaux ; une vente garde son coût si le coût change ; relancer le seed n'ajoute ni ne réécrit rien |
| `test_events.py` | Vrai Redis : `order.paid` enregistré ; `payment.failed` ignoré ; doublon sans second appel gRPC ; Order Service arrêté → événement gardé en attente, puis enregistré à son retour ; commande inconnue et événement illisible → `events.dead-letter` |
| `test_grpc.py` | Vrai serveur gRPC et vrai Catalogue : 29 produits avec photo et totaux cohérents ; filtre Pizzas ; tris ; tri inconnu → `INVALID_ARGUMENT` ; une vente apparaît dans les chiffres ; chaque article réel du Catalogue a un coût de revient |

Résultats obtenus :

```
admin-service   : 35 passed
alembic check   : No new upgrade operations detected.
catalog / order / payment : 27 / 34 / 41 passed (inchangés)
```

Vérifié aussi, de bout en bout avec les vrais services Docker : une commande de 2 Chicken Burgers payée avec la carte de test 4242 fait passer le produit de +2 unités vendues, +27,20 € de ventes et +7,44 € de dépenses sur la page. Dans un navigateur (Edge sans interface, Playwright) : badge des ventes, les 4 tris de la page Produits, filtre Pizzas, tris de l'histogramme, infobulle à la souris et au clavier, vue tableau, affichage mobile, aucune erreur dans la console. `npm run build` et `npm run lint` passent.

Kubernetes : `kubectl kustomize k8s` et `kubectl kustomize k8s-istio` produisent les manifests sans erreur, et l'image tourne en utilisateur 10001 avec un système de fichiers en lecture seule. Le déploiement dans un vrai cluster minikube **n'a pas été testé**.

### Limites

| Limite | Explication |
|---|---|
| Pas d'authentification | N'importe qui peut ouvrir `/admin` et voir les bénéfices. À corriger avec les comptes (rôle administrateur vérifié par l'Admin Service, et route Envoy/Istio protégée) |
| Coûts estimés, non modifiables | Les coûts sont des hypothèses, modifiables seulement en base ou dans `cost_data.py` (qui n'écrase pas les valeurs existantes). Une page de saisie des coûts serait l'étape suivante |
| Historique limité | Au premier démarrage, seules les ventes encore présentes dans le stream (10 000 derniers événements) sont récupérées |
| Appels au Catalogue | « Toute la carte » appelle le Catalogue une fois par catégorie (10 appels). Acceptable pour 9 catégories ; un `ListProducts` global l'éviterait |
| Commandes payées par catégorie | Ce total compte les commandes contenant au moins un produit de la catégorie ; une commande mixte compte dans plusieurs catégories |
| Produit retiré de la carte | Ses ventes restent en base, mais n'apparaissent plus sur la page, qui part de la carte actuelle |

---

## O. Le Payment Service et les événements Redis

### Le besoin

Une commande validée n'est pas encore payée. Le client saisit sa carte sur une page de paiement ; la commande passe à **payée** ou **paiement refusé**. Le paiement est **simulé** : aucun prestataire réel, aucune donnée bancaire réelle.

| Carte de test | Résultat |
|---|---|
| `4242 4242 4242 4242` (Visa), `5555 5555 5555 4444` (Mastercard) | Paiement accepté |
| `4000 0000 0000 0002` | Paiement refusé (« Carte refusée par la banque. ») |

### Pourquoi des événements plutôt qu'un appel direct

L'Order Service et le Payment Service **ne s'appellent jamais** : ils échangent des événements par **Redis Streams**. Si l'un des deux est arrêté, les événements l'attendent dans Redis ; aucun paiement n'est perdu et aucun service ne bloque l'autre.

```mermaid
sequenceDiagram
    participant F as Frontend
    participant O as Order Service
    participant R as Redis
    participant P as Payment Service
    F->>O: CreateOrder (gRPC)
    O->>O: commande AWAITING_PAYMENT + outbox (une transaction)
    O->>R: order.created (stream orders.events)
    R->>P: groupe payment-service
    P->>P: paiement PENDING avec le montant de la commande
    F->>P: SubmitPayment (gRPC, carte)
    P->>P: validation de la carte (simulée)
    P->>R: order.paid ou payment.failed (stream payments.events)
    R->>O: groupe order-service
    O->>O: commande PAID ou PAYMENT_FAILED
```

| Stream | Publié par | Lu par (consumer group) | Événements |
|---|---|---|---|
| `orders.events` | Order Service | Payment Service | `order.created` (identifiant et montant) |
| `payments.events` | Payment Service | Order Service, Admin Service | `order.paid`, `payment.failed` |
| `events.dead-letter` | tous | (analyse manuelle) | événements illisibles mis de côté |

### Fiabilité

| Risque | Solution |
|---|---|
| Redis indisponible au moment de la commande | **Outbox transactionnelle** : l'événement est écrit dans PostgreSQL (`outbox_events`) dans la même transaction que la commande, puis publié dès que Redis répond |
| Événement reçu deux fois | **Idempotence** : un seul paiement par commande (contrainte d'unicité). Testé : 8 envois simultanés donnent un seul paiement |
| Service arrêté pendant un traitement | Pas de `XACK` : l'événement est repris par `XAUTOCLAIM` |
| Événement illisible | Copié dans `events.dead-letter`, puis confirmé, pour ne pas bloquer la file |
| Stream qui grossit sans fin | `MAXLEN ~ 10000` |

Vérifié : Redis arrêté pendant un paiement, puis relancé → la commande passe bien à `PAID`.

### Sécurité des données de carte

- Le **montant n'est jamais envoyé par le navigateur** : le Payment Service le reçoit de l'Order Service par l'événement `order.created`.
- Le numéro complet et le CVV ne sont **jamais stockés** : ni en base, ni dans Redis, ni dans les événements, ni dans les logs. La base garde seulement la marque, les 4 derniers chiffres, le nom du titulaire et la date d'expiration.
- Vérifié par un test automatique (`test_card_privacy.py`) et par une recherche dans 562 lignes de logs, la base et Redis : aucun numéro ni CVV trouvé.

### Tests

`docker compose exec payment-service pytest -v` : **41 tests** passés ; Order Service : **34 tests** passés.

---

## P. Kubernetes et Istio

### De l'image au cluster

```mermaid
flowchart LR
    D["Dockerfile<br/>(1 par service)"] -- "docker build" --> I["Image versionnée<br/>ex. foodrush-order-service:1.2.1"]
    I -- "docker push" --> H[("Docker Hub<br/>rayanederridj/*")]
    H -- "kubectl apply -k k8s-istio" --> K["Cluster minikube<br/>namespace foodrush"]
```

| Image (Docker Hub) | Version |
|---|---|
| `rayanederridj/foodrush-catalog-service` | 1.0.1 |
| `rayanederridj/foodrush-order-service` | 1.2.1 |
| `rayanederridj/foodrush-payment-service` | 1.1.1 |
| `rayanederridj/foodrush-admin-service` | 1.0.1 |
| `rayanederridj/foodrush-frontend` | 1.3.1 |

Les images ont toujours une **version** (jamais `latest`) : on sait exactement ce qui tourne, et on peut revenir en arrière.

### Les ressources

| Ressource | Pour quoi | Fichiers |
|---|---|---|
| **Deployment + Service** | Un par microservice (catalog, order, payment, admin), plus le frontend et Envoy | `k8s/*-service.yaml`, `k8s/frontend.yaml`, `k8s/envoy.yaml` |
| **StatefulSet + volume** | Les 4 PostgreSQL et Redis : chaque base garde ses données si le pod redémarre | `k8s/*-db.yaml`, `k8s/redis.yaml` |
| **Secret** | Mots de passe des bases et de Redis, créé depuis `.env.k8s` (non commité) | `k8s/.env.k8s.example` |
| **ConfigMap** | Configuration d'Envoy | créé depuis `infrastructure/envoy.yaml` |
| **Sondes** | `startupProbe`, `readinessProbe`, `livenessProbe` sur `/health` : Kubernetes n'envoie du trafic qu'aux pods prêts et relance un pod bloqué | chaque `*-service.yaml` |
| **Kustomize** | `k8s/` = application seule ; `k8s-istio/` = la même chose + Gateway + mTLS | `kustomization.yaml` |

Au premier lancement, les services affichent souvent **1 redémarrage** : ils démarrent avant que leur base soit prête, s'arrêtent, et Kubernetes les relance. C'est l'auto-réparation de Kubernetes.

### La Gateway Istio

Istio ajoute à chaque pod un **sidecar** (un proxy Envoy) : les pods affichent `2/2`. L'**Istio Gateway** est la seule porte d'entrée du cluster ; un **VirtualService** route les requêtes :

| Chemin | Destination |
|---|---|
| `/grpc/*` | Envoy (gRPC-Web → gRPC), puis le bon microservice |
| tout le reste | le frontend (nginx) |

```mermaid
flowchart LR
    U["Navigateur"] --> G["Istio Gateway<br/>(istio-ingressgateway)"]
    G -- "/" --> FE["frontend"]
    G -- "/grpc/" --> EN["envoy"]
    EN --> CS["catalog-service"]
    EN --> OS["order-service"]
    EN --> PS["payment-service"]
    EN --> AS["admin-service"]
    OS -- gRPC --> CS
    AS -- gRPC --> CS
    AS -- gRPC --> OS
    OS <-- "événements" --> RD[("redis")]
    PS <-- "événements" --> RD
    RD --> AS
```

Le frontend n'est plus exposé en NodePort dans la version Istio : tout passe par la Gateway.

### Vérifié dans un cluster minikube (Istio 1.32.1, Calico)

Pods en `2/2`, site accessible par la Gateway (HTTP 200), commande payée avec la carte 4242 → `PAID`, tests 34 (Order) et 41 (Payment) passés **dans le cluster**. L'Admin Service, ajouté ensuite, a été validé avec `kubectl kustomize` mais pas encore redéployé dans un cluster.

---

## Q. Sécurité

### Q.1 RBAC

Fichier `k8s/rbac.yaml`.

- **Un ServiceAccount par composant**, avec `automountServiceAccountToken: false` : aucun pod ne reçoit de jeton pour parler à l'API Kubernetes. Si un service est piraté, il ne peut pas piloter le cluster.
- **Deux rôles pour les humains**, limités au namespace `foodrush` :

| Rôle | Groupe | Droits | Interdit |
|---|---|---|---|
| `foodrush-viewer` | `foodrush-viewers` | lire pods, logs, services, événements, deployments | toute modification, les Secrets |
| `foodrush-deployer` | `foodrush-deployers` | lire, et créer ou mettre à jour deployments, statefulsets, services | supprimer, lire les Secrets |

Vérification :

```powershell
kubectl auth can-i get pods -n foodrush --as=system:serviceaccount:foodrush:payment-service  # no
kubectl auth can-i list pods -n foodrush --as=alice --as-group=foodrush-viewers        # yes
kubectl auth can-i delete pods -n foodrush --as=alice --as-group=foodrush-viewers      # no
kubectl auth can-i get secrets -n foodrush --as=alice --as-group=foodrush-viewers      # no
kubectl auth can-i update deployments -n foodrush --as=bob --as-group=foodrush-deployers  # yes
kubectl auth can-i delete deployments -n foodrush --as=bob --as-group=foodrush-deployers  # no
```

### Q.2 Chiffrement des échanges : mTLS Istio

Fichier `k8s-istio/mtls.yaml` : `PeerAuthentication` en mode **STRICT**. Tous les échanges entre pods (gRPC, PostgreSQL, Redis) sont **chiffrés et authentifiés** par les sidecars ; une connexion en clair est refusée. Chaque service a une identité (son ServiceAccount) vérifiée par certificat.

### Q.3 Pods durcis

Chaque conteneur applicatif :

| Réglage | Effet |
|---|---|
| `runAsNonRoot`, `runAsUser: 10001` | jamais root |
| `readOnlyRootFilesystem: true` | un attaquant ne peut pas modifier les fichiers du conteneur |
| `allowPrivilegeEscalation: false`, `capabilities: drop: [ALL]` | aucun privilège Linux supplémentaire |
| `seccompProfile: RuntimeDefault` | appels système filtrés |
| `resources` (requests/limits) | un service ne peut pas consommer toute la machine |

Limite : `catalog-db` et `order-db` démarrent encore en root (l'image PostgreSQL passe ensuite à l'utilisateur `postgres`) ; `payment-db`, `admin-db` et Redis sont non-root dès le départ.

### Q.4 Réseau : NetworkPolicies

Fichier `k8s/network-policies.yaml`, appliqué par Calico. Par défaut **tout est interdit** (`default-deny-ingress`), puis seuls les flux nécessaires sont ouverts : chaque base n'est joignable que par son service, Redis seulement par Order, Payment et Admin, les microservices seulement par Envoy (et entre eux quand c'est prévu).

Test : un pod lancé depuis un autre namespace ne peut pas joindre Redis.

```powershell
kubectl run intrus -n default --image=rayanederridj/foodrush-catalog-service:1.0.1 --restart=Never -i --rm --command -- python -c "import socket; socket.create_connection(('redis.foodrush', 6379), 4)"
# résultat attendu : TimeoutError
```

Vérifié dans le cluster : Redis, `payment-db` et l'Order Service refusent un pod étranger (délai dépassé), le frontend aussi (connexion réinitialisée).

### Q.5 Secrets et registry

- **Aucun mot de passe dans les YAML commités** : ils sont dans un Secret Kubernetes créé depuis `.env.k8s`, ignoré par git.
- **Docker Hub** : double authentification (2FA) activée sur le compte, et `docker login` fait avec un **jeton d'accès personnel** (Personal Access Token) aux droits limités, jamais avec le mot de passe.
- Images **versionnées**, jamais `latest`.

### Q.6 Contrôle de sécurité des images

Les images sont analysées avec **Docker Scout** (inclus dans Docker Desktop) pour trouver les vulnérabilités connues (CVE) :

```powershell
docker scout quickview rayanederridj/foodrush-payment-service:1.1.1
docker scout cves --only-severity critical,high rayanederridj/foodrush-payment-service:1.1.1
```

Alternative équivalente : **Trivy** (`trivy image <image>` pour les images, `trivy config .\k8s` pour les manifests).

**Avant correction** (`docker scout quickview`, décembre 2026) :

| Image | Image de base | Critiques | Hautes | Moyennes | Basses |
|---|---|---|---|---|---|
| catalog-service 1.0.0 | `python:3.12-slim` | 2 | 7 | 15 | 41 |
| order-service 1.2.0 | `python:3.12-slim` | 2 | 7 | 15 | 41 |
| payment-service 1.1.0 | `python:3.12-slim` | 2 | 7 | 15 | 41 |
| admin-service 1.0.0 | `python:3.12-slim` | 2 | 7 | 15 | 41 |
| frontend 1.3.0 | `nginx:1.27-alpine` | 18 | 69 | 83 | 26 |

Analyse :

- **Toutes les failles viennent de l'image de base** (les chiffres de l'image et de sa base sont identiques) : nos dépendances et notre code n'en ajoutent aucune.
- Les services Python avaient été construits avec une **copie ancienne** de `python:3.12-slim` gardée en cache ; Docker Scout indique que la version à jour de cette même image n'a plus que 2 critiques et 1 haute.
- Le frontend utilisait **nginx 1.27**, une branche ancienne de nginx. La branche stable actuelle, `nginx:1.30-alpine`, passe de 18 à **1 critique** et de 69 à **4 hautes** (scan de l'image de base seule).
- Scout signale aussi « Image runs as the root user » pour nginx : c'est l'image seule. Dans Kubernetes, `k8s/frontend.yaml` impose `runAsNonRoot` et l'utilisateur 101 (section Q.3).

**Correction appliquée** :

1. `frontend/Dockerfile` : `FROM nginx:1.27-alpine` remplacé par `FROM nginx:1.30-alpine` ;
2. toutes les images reconstruites avec `docker build --pull`, qui force le téléchargement de la dernière version de l'image de base au lieu de la copie en cache ;
3. nouveaux numéros de version (catalog 1.0.1, order 1.2.1, payment 1.1.1, admin 1.0.1, frontend 1.3.1) : une version publiée n'est jamais réécrite.

**Après correction** (nouveau scan des images publiées) :

| Image | Image de base | Critiques | Hautes | Moyennes | Basses | Failles corrigeables restantes |
|---|---|---|---|---|---|---|
| catalog-service 1.0.1 | `python:3.12-slim` | 2 | 1 | 10 | 28 | **aucune** |
| order-service 1.2.1 | `python:3.12-slim` | 2 | 1 | 10 | 28 | **aucune** |
| payment-service 1.1.1 | `python:3.12-slim` | 2 | 1 | 10 | 28 | **aucune** |
| admin-service 1.0.1 | `python:3.12-slim` | 2 | 1 | 10 | 28 | **aucune** |
| frontend 1.3.1 | `nginx:1.30-alpine` | 1 | 4 | 2 | 1 | 1 critique, 4 hautes |

| Bilan | Avant | Après |
|---|---|---|
| Failles critiques (5 images) | 26 | **9** |
| Failles hautes (5 images) | 97 | **8** |
| Failles « high-profile » (très exploitées) | 2 | **0** |

- **Services Python** : Docker Scout ne trouve plus **aucune faille critique ou haute corrigeable**. Les 2 critiques restantes n'ont pas encore de correctif publié par Debian (l'éditeur de l'image de base) ; elles disparaîtront à une prochaine reconstruction.
- **Frontend** : il reste 1 critique et 4 hautes dans les paquets d'Alpine de l'image nginx. Elles seront corrigées dès que l'image officielle `nginx:1.30-alpine` sera republiée, par un simple `docker build --pull`.
- « Image runs as the root user » reste affiché : c'est le comportement de l'image seule. En cluster, chaque pod est forcé en utilisateur non-root par son `securityContext` (section Q.3).

C'est la démarche normale : scanner, corriger, re-scanner à chaque nouvelle version.

---

## R. Correspondance avec le barème

| Palier | Exigence | Réalisation | Où |
|---|---|---|---|
| 10/20 | Un service, Dockerfile, Docker Hub, Deployment + Service | 4 microservices + frontend, chacun avec son Dockerfile et son image versionnée | `services/*/Dockerfile`, section P |
| Bonus | gRPC | Toutes les communications en gRPC (gRPC-Web pour le navigateur via Envoy) | `contracts/*.proto`, section H |
| 12/20 | Gateway | Istio Gateway + VirtualService | `k8s-istio/gateway.yaml`, section P |
| 14/20 | Deux services qui communiquent | Order → Catalog, Admin → Catalog et Order, en gRPC | sections G, N |
| 15/20 | Troisième service par événements Redis | Payment ↔ Order par Redis Streams ; Admin abonné à `payments.events` | section O |
| 16/20 | Base de données | 4 PostgreSQL (une par service), volumes persistants | sections F, G, N, P |
| 18/20 | Sécuriser le cluster | RBAC, mTLS STRICT, NetworkPolicies, pods durcis, Secrets, Docker Hub (2FA, jeton), scan des images | section Q |
| 20/20 | Cloud (bonus) | *Non réalisé* (voir le README pour la marche à suivre sur GKE) | — |
