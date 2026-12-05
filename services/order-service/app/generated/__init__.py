"""
Code Python GÉNÉRÉ automatiquement (ne pas modifier à la main) depuis :
  - contracts/order.proto   : le serveur de ce service ;
  - contracts/catalog.proto : le client qui appelle le Catalog Service.

Régénération (depuis services/order-service) :
    python -m grpc_tools.protoc -I ../../contracts --python_out=app/generated --pyi_out=app/generated --grpc_python_out=app/generated ../../contracts/order.proto ../../contracts/catalog.proto

Les fichiers générés *_pb2_grpc.py contiennent "import xxx_pb2" (import absolu).
On ajoute donc ce dossier au chemin de recherche Python pour que cet import fonctionne.
"""

import os
import sys

sys.path.append(os.path.dirname(__file__))
