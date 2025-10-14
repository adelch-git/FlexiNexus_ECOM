"""
Tests réels pour l'adaptateur GitHub - Non mockés
"""

import os
import pytest
from typing import Dict, Any

import sys
import os

# Ajouter le répertoire racine au chemin Python
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), '..')))

from curateur_cadeaux.backend.app.adapters.github.adapter import GitHubAdapter
from curateur_cadeaux.backend.app.adapters.base.adapter_interface import AdapterResponse


class TestGitHubAdapterReal:
    """Tests réels pour l'adaptateur GitHub."""

    @pytest.fixture
    def adapter(self):
        """Fixture pour créer un adaptateur GitHub."""
        # Utiliser un token GitHub si disponible, sinon utiliser l'API publique avec des limites
        token = os.environ.get("GITHUB_TOKEN", "")
        return GitHubAdapter(
            base_url="https://api.github.com",
            auth_token=token
        )

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_adapter_initialization(self, adapter):
        """Test d'initialisation de l'adaptateur GitHub."""
        assert adapter.base_url == "https://api.github.com"
        assert adapter.platform_name == "github"
        assert hasattr(adapter, "auth_token")

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_search_repositories(self, adapter):
        """Test de recherche de dépôts GitHub."""
        # Rechercher des dépôts Python populaires
        response = await adapter.search_repositories(
            query="language:python stars:>1000",
            sort="stars",
            order="desc",
            limit=5
        )
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert len(response.data) <= 5  # Respecte la limite
        assert isinstance(response.data, list)
        
        # Vérifier la structure des données
        first_repo = response.data[0]
        assert "id" in first_repo
        assert "name" in first_repo
        assert "full_name" in first_repo
        assert "html_url" in first_repo
        assert "description" in first_repo
        assert "stargazers_count" in first_repo
        
        # Vérifier les métadonnées
        assert response.metadata.get("total_count") is not None
        assert response.metadata.get("query") == "language:python stars:>1000"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_get_repository(self, adapter):
        """Test de récupération d'un dépôt spécifique."""
        # Récupérer un dépôt connu
        repo_owner = "python"
        repo_name = "cpython"
        response = await adapter.get_repository(repo_owner, repo_name)
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, dict)
        
        # Vérifier la structure des données
        assert response.data.get("name") == "cpython"
        assert response.data.get("full_name") == "python/cpython"
        assert "description" in response.data
        assert "stargazers_count" in response.data
        assert "forks_count" in response.data
        
        # Vérifier les métadonnées
        assert response.metadata.get("owner") == repo_owner
        assert response.metadata.get("repo") == repo_name

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_list_repository_issues(self, adapter):
        """Test de récupération des issues d'un dépôt."""
        # Récupérer les issues d'un dépôt connu
        repo_owner = "python"
        repo_name = "cpython"
        response = await adapter.list_repository_issues(
            owner=repo_owner,
            repo=repo_name,
            state="open",
            limit=5
        )
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, list)
        assert len(response.data) <= 5  # Respecte la limite
        
        if len(response.data) > 0:
            # Vérifier la structure des données
            first_issue = response.data[0]
            assert "number" in first_issue
            assert "title" in first_issue
            assert "state" in first_issue
            assert first_issue.get("state") == "open"
        
        # Vérifier les métadonnées
        assert response.metadata.get("owner") == repo_owner
        assert response.metadata.get("repo") == repo_name
        assert response.metadata.get("state") == "open"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_list_repository_pulls(self, adapter):
        """Test de récupération des pull requests d'un dépôt."""
        # Récupérer les pull requests d'un dépôt connu
        repo_owner = "python"
        repo_name = "cpython"
        response = await adapter.list_repository_pulls(
            owner=repo_owner,
            repo=repo_name,
            state="open",
            limit=5
        )
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, list)
        assert len(response.data) <= 5  # Respecte la limite
        
        if len(response.data) > 0:
            # Vérifier la structure des données
            first_pr = response.data[0]
            assert "number" in first_pr
            assert "title" in first_pr
            assert "state" in first_pr
            assert first_pr.get("state") == "open"
        
        # Vérifier les métadonnées
        assert response.metadata.get("owner") == repo_owner
        assert response.metadata.get("repo") == repo_name
        assert response.metadata.get("state") == "open"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_search_users(self, adapter):
        """Test de recherche d'utilisateurs GitHub."""
        # Rechercher des utilisateurs populaires
        response = await adapter.search_users(
            query="followers:>1000",
            sort="followers",
            order="desc",
            limit=5
        )
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert len(response.data) <= 5  # Respecte la limite
        assert isinstance(response.data, list)
        
        # Vérifier la structure des données
        first_user = response.data[0]
        assert "id" in first_user
        assert "login" in first_user
        assert "html_url" in first_user
        
        # Vérifier les métadonnées
        assert response.metadata.get("total_count") is not None
        assert response.metadata.get("query") == "followers:>1000"

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_error_handling_invalid_repo(self, adapter):
        """Test de gestion des erreurs avec un dépôt invalide."""
        # Tenter de récupérer un dépôt qui n'existe pas
        response = await adapter.get_repository("invalid-user-12345", "invalid-repo-67890")
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is False
        assert response.error is not None
        assert "404" in response.error or "not found" in response.error.lower()

    @pytest.mark.asyncio
    @pytest.mark.network
    async def test_rate_limit_handling(self, adapter):
        """Test de récupération des informations de limite de taux."""
        # Récupérer les informations de limite de taux
        response = await adapter.get_rate_limit_info()
        
        # Vérifications
        assert isinstance(response, AdapterResponse)
        assert response.success is True
        assert isinstance(response.data, dict)
        
        # Vérifier la structure des données
        assert "rate" in response.data
        assert "resources" in response.data
        
        rate_info = response.data.get("rate", {})
        assert "limit" in rate_info
        assert "remaining" in rate_info
        assert "reset" in rate_info
        
        # Vérifier les métadonnées
        assert "rate_limit" in response.metadata