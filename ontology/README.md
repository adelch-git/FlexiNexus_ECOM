# Ontology packages

Chaque plateforme possède désormais son propre sous-répertoire. Par défaut :

- `ontology/amazon/` : concepts maison (intentions, personas, occasions) + synonymes.
- `generated/amazon/` (voir répertoire sibling) : données auto-générées depuis le catalogue.

L’endpoint admin `/admin/rebuild-generated` ou le script `python tools/generate_from_amazon.py` régénèrent `generated/amazon/*`.
