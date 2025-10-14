"""
Test pour l'adaptateur Amazon - Test réel (non mocké)
"""

import os
import pytest
import sys
import os

# Ajouter le répertoire racine au chemin Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

# Import direct depuis le chemin correct
from curateur_cadeaux.backend.app.adapters.amazon.adapter import AmazonAdapter
from curateur_cadeaux.backend.app.adapters.base.adapter_interface import AdapterResponse

@pytest.mark.e2e
@pytest.mark.network
def test_amazon_adapter_search_products():
    """Test de recherche de produits avec l'adaptateur Amazon."""
    # Configuration
    adapter = AmazonAdapter()
    
    # Vérifier que les credentials sont disponibles
    assert os.environ.get("AMAZON_ACCESS_KEY"), "AMAZON_ACCESS_KEY manquante"
    assert os.environ.get("AMAZON_SECRET_KEY"), "AMAZON_SECRET_KEY manquante"
    assert os.environ.get("AMAZON_PARTNER_TAG"), "AMAZON_PARTNER_TAG manquante"
    
    # Exécuter la recherche
    query = "python programming book"
    response = adapter.search_products(query, limit=5)
    
    # Vérifications
    assert isinstance(response, AdapterResponse)
    assert response.success is True
    assert len(response.data) > 0
    assert response.data[0].get("title")
    assert response.data[0].get("price")
    assert response.data[0].get("url")
    
    # Vérifier les métadonnées
    assert response.metadata.get("total_results") > 0
    assert response.metadata.get("query") == query

@pytest.mark.e2e
@pytest.mark.network
def test_amazon_adapter_get_product_details():
    """Test de récupération des détails d'un produit avec l'adaptateur Amazon."""
    # Configuration
    adapter = AmazonAdapter()
    
    # Vérifier que les credentials sont disponibles
    assert os.environ.get("AMAZON_ACCESS_KEY"), "AMAZON_ACCESS_KEY manquante"
    assert os.environ.get("AMAZON_SECRET_KEY"), "AMAZON_SECRET_KEY manquante"
    assert os.environ.get("AMAZON_PARTNER_TAG"), "AMAZON_PARTNER_TAG manquante"
    
    # ASIN connu pour un livre Python (à remplacer par un ASIN valide)
    asin = "1449355730"  # Learning Python, 5th Edition
    
    # Récupérer les détails
    response = adapter.get_product_details(asin)
    
    # Vérifications
    assert isinstance(response, AdapterResponse)
    assert response.success is True
    assert response.data.get("asin") == asin
    assert response.data.get("title")
    assert response.data.get("description")
    assert response.data.get("price")
    assert response.data.get("images")
    
    # Vérifier les métadonnées
    assert response.metadata.get("source") == "amazon"
    assert response.metadata.get("asin") == asin

@pytest.mark.e2e
@pytest.mark.network
def test_amazon_adapter_error_handling():
    """Test de gestion des erreurs avec l'adaptateur Amazon."""
    # Configuration
    adapter = AmazonAdapter()
    
    # ASIN invalide
    invalid_asin = "INVALID1234567890"
    
    # Récupérer les détails avec un ASIN invalide
    response = adapter.get_product_details(invalid_asin)
    
    # Vérifications
    assert isinstance(response, AdapterResponse)
    assert response.success is False
    assert response.error is not None
    assert "invalid" in response.error.lower() or "not found" in response.error.lower()