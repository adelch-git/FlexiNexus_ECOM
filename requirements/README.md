# Gift Genie Requirements

Ce répertoire contient les fichiers de dépendances organisés de manière hiérarchique pour le projet Gift Genie (FlexiNexus).

## Structure des Fichiers

La structure hiérarchique permet d'installer uniquement les dépendances nécessaires selon le contexte d'utilisation:

```
requirements/
├── README.md                    # Ce fichier
├── requirements.txt             # Fichier principal (inclut tout)
├── requirements-core.txt        # Dépendances minimales
├── requirements-ml.txt          # Dépendances ML (inclut core)
├── requirements-rag.txt         # Dépendances RAG (inclut ml)
├── requirements-dev.txt         # Dépendances développement (inclut rag)
├── requirements-observability.txt # Dépendances monitoring
├── requirements-integrations.txt  # Dépendances intégrations
└── requirements-ci.txt          # Dépendances CI/CD
```

## Installation

### Production Minimale
```bash
pip install -r requirements/requirements-core.txt
```

### Production avec ML
```bash
pip install -r requirements/requirements-ml.txt
```

### Production avec RAG
```bash
pip install -r requirements/requirements-rag.txt
```

### Environnement de Développement Complet
```bash
pip install -r requirements/requirements.txt
```

### Environnement CI/CD
```bash
pip install -r requirements/requirements-ci.txt
```

### Monitoring et Observabilité
```bash
pip install -r requirements/requirements-core.txt -r requirements/requirements-observability.txt
```

### Intégrations Tierces
```bash
pip install -r requirements/requirements-core.txt -r requirements/requirements-integrations.txt
```

## Maintenance

Pour maintenir ces fichiers:

1. Ajoutez les nouvelles dépendances au fichier approprié selon leur catégorie
2. Respectez le format de version précis (ex: `package==1.2.3`)
3. Organisez les dépendances par sections avec des commentaires
4. Testez régulièrement l'installation dans un environnement propre

## Bonnes Pratiques

- Utilisez des environnements virtuels pour tester les installations
- Vérifiez les conflits de dépendances avec `pip check`
- Mettez à jour les versions de sécurité régulièrement
- Documentez les changements majeurs dans ce README