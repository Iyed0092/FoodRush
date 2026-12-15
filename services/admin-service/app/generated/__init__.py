"""
Code Python GÉNÉRÉ automatiquement depuis contracts/admin.proto, catalog.proto et
order.proto (ne pas modifier à la main).

Régénération (depuis services/admin-service) :
    python -m grpc_tools.protoc -I ../../contracts --python_out=app/generated --pyi_out=app/generated --grpc_python_out=app/generated ../../contracts/admin.proto ../../contracts/catalog.proto ../../contracts/order.proto

Les fichiers générés contiennent "import catalog_pb2" (import absolu).
On ajoute donc ce dossier au chemin de recherche Python pour que cet import fonctionne.
"""

import os
import sys

sys.path.append(os.path.dirname(__file__))
