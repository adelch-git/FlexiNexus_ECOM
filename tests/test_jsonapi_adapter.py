"""
Tests pour l'adaptateur JSONAPI - Tests réels (non mockés)
"""

import os
import pytest
import httpx
from unittest.mock import patch

import sys
import os

# Ajouter le répertoire racine au chemin Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from curateur_cadeaux.backend.app.adapters.jsonapi.adapter import JSONAPIAdapter
from curateur_cadeaux.backend.app.adapters.base.adapter_interface import AdapterResponse


class TestJSONAPIAdapter:
    """Tests pour l'adaptateur JSONAPI."""

    @pytest.fixture
    def adapter(self):
        """Fixture pour créer un adaptateur JSONAPI."""
        # Utiliser une API JSONAPI publique pour les tests
        # JSONPlaceholder offre une API REST compatible avec JSONAPI
        return JSONAPIAdapter(
            base_url="https://jsonplaceholder.typicode.com",
            auth_type="none"
        )

    @pytest.mark.asyncio
    async def test_adapter_initialization(self, adapter):
        """Test d'initialisation de l'adaptateur JSONAPI."""
        assert adapter.base_url == "https://jsonplaceholder.typicode.com"
        assert adapter.auth_type == "none"
        assert adapter.platform_name == "jsonapi"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_get_resource_collection(self, adapter):
        """Test de récupération d'une collection de ressources."""
        # Récupérer la liste des posts
        response = await adapter.get_resource_collection("posts", limit=5)
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert len(response.data) <= 5  # Respecte la limite
        assert isinstance(response.data, list)
        
        # Vérifier la structure des données
        first_item = response.data[0]
        assert "id" in first_item
        assert "title" in first_item
        assert "body" in first_item
        
        # Vérifier les métadonnées
        assert response.metadata.get("resource_type") == "posts"
        assert response.metadata.get("total_count") is not None

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_get_resource_by_id(self, adapter):
        """Test de récupération d'une ressource par ID."""
        # Récupérer un post spécifique
        response = await adapter.get_resource_by_id("posts", "1")
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, dict)
        
        # Vérifier la structure des données
        assert response.data.get("id") == 1
        assert "title" in response.data
        assert "body" in response.data
        
        # Vérifier les métadonnées
        assert response.metadata.get("resource_type") == "posts"
        assert response.metadata.get("resource_id") == "1"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_get_related_resources(self, adapter):
        """Test de récupération de ressources liées."""
        # Récupérer les commentaires liés à un post
        response = await adapter.get_related_resources("posts", "1", "comments")
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, list)
        assert len(response.data) > 0
        
        # Vérifier la structure des données
        first_comment = response.data[0]
        assert "id" in first_comment
        assert "name" in first_comment
        assert "email" in first_comment
        assert "body" in first_comment
        
        # Vérifier les métadonnées
        assert response.metadata.get("parent_resource_type") == "posts"
        assert response.metadata.get("parent_resource_id") == "1"
        assert response.metadata.get("related_resource_type") == "comments"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_search_resources(self, adapter):
        """Test de recherche de ressources."""
        # Rechercher des posts avec un filtre
        response = await adapter.search_resources(
            resource_type="posts",
            filters={"userId": 1},
            limit=3
        )
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, list)
        assert len(response.data) <= 3  # Respecte la limite
        
        # Vérifier que tous les résultats correspondent au filtre
        for item in response.data:
            assert item.get("userId") == 1
        
        # Vérifier les métadonnées
        assert response.metadata.get("resource_type") == "posts"
        assert response.metadata.get("filters") == {"userId": 1}

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_error_handling_invalid_resource(self, adapter):
        """Test de gestion des erreurs avec une ressource invalide."""
        # Tenter de récupérer une ressource qui n'existe pas
        response = await adapter.get_resource_collection("invalid_resource")
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is False
        assert response.error is not None
        assert "404" in response.error or "not found" in response.error.lower()

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_error_handling_invalid_id(self, adapter):
        """Test de gestion des erreurs avec un ID invalide."""
        # Tenter de récupérer une ressource avec un ID qui n'existe pas
        response = await adapter.get_resource_by_id("posts", "999999")
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is False
        assert response.error is not None
        assert "404" in response.error or "not found" in response.error.lower()

    @pytest.mark.asyncio
    async def test_connection_error_handling(self, adapter):
        """Test de gestion des erreurs de connexion."""
        # Simuler une erreur de connexion
        with patch("httpx.AsyncClient.get", side_effect=httpx.ConnectError("Connection error")):
            response = await adapter.get_resource_collection("posts")
            
            # Vérifications
            assert isinstance(response, AdapterResponse)
            assert response.success is False
            assert response.error is not None
            assert "connection" in response.error.lower()