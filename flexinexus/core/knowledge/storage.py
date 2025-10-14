"""
Knowledge Base Storage - Système de persistance multi-niveaux.

Implémente :
- InMemoryStorage : Cache rapide en mémoire
- PersistentStorage : Stockage sur disque (JSON/YAML)
- RedisStorage : Cache distribué (future)
"""

import json
import logging
import os
from abc import ABC, abstractmethod
from pathlib import Path
from typing import Dict, List, Optional

import yaml

from .base import KnowledgeBase, KnowledgeEntry

logger = logging.getLogger(__name__)

# Import metrics (optional)
try:
    from flexinexus.core.metrics.prometheus import get_metrics_registry
    METRICS_AVAILABLE = True
except ImportError:
    METRICS_AVAILABLE = False
    logger.debug("Metrics not available for KB storage")


class KnowledgeStorage(ABC):
    """Interface abstraite pour le stockage de la Knowledge Base."""
    
    @abstractmethod
    async def save(self, kb: KnowledgeBase) -> bool:
        """Sauvegarde la Knowledge Base."""
        pass
    
    @abstractmethod
    async def load(self) -> Optional[KnowledgeBase]:
        """Charge la Knowledge Base."""
        pass
    
    @abstractmethod
    async def save_entry(self, entry: KnowledgeEntry) -> bool:
        """Sauvegarde une entrée individuelle."""
        pass
    
    @abstractmethod
    async def load_entry(self, entry_id: str) -> Optional[KnowledgeEntry]:
        """Charge une entrée individuelle."""
        pass


class InMemoryStorage(KnowledgeStorage):
    """Stockage en mémoire - rapide mais volatile."""
    
    def __init__(self):
        self._kb: Optional[KnowledgeBase] = None
        self._entries: Dict[str, KnowledgeEntry] = {}
    
    async def save(self, kb: KnowledgeBase) -> bool:
        """Sauvegarde en mémoire."""
        self._kb = kb
        self._entries = kb.entries.copy()
        logger.debug(f"Saved {len(kb.entries)} entries to memory")
        return True
    
    async def load(self) -> Optional[KnowledgeBase]:
        """Charge depuis mémoire."""
        if self._kb is None:
            logger.warning("No Knowledge Base in memory")
            return None
        
        logger.debug(f"Loaded {len(self._kb.entries)} entries from memory")
        return self._kb
    
    async def save_entry(self, entry: KnowledgeEntry) -> bool:
        """Sauvegarde une entrée."""
        self._entries[entry.id] = entry
        if self._kb:
            self._kb.add_entry(entry)
        return True
    
    async def load_entry(self, entry_id: str) -> Optional[KnowledgeEntry]:
        """Charge une entrée."""
        return self._entries.get(entry_id)


class PersistentStorage(KnowledgeStorage):
    """
    Stockage persistant sur disque.
    
    Structure:
    knowledge_base/
    ├── metadata.json          # Métadonnées globales
    ├── entries/               # Entrées individuelles
    │   ├── <entry_id>.json
    │   └── ...
    └── indices/               # Index pour recherche rapide
        ├── by_domain.json
        ├── by_pattern.json
        └── by_source.json
    """
    
    def __init__(self, base_path: Path):
        self.base_path = base_path
        self.entries_path = base_path / "entries"
        self.indices_path = base_path / "indices"
        
        # Création des répertoires
        self.base_path.mkdir(parents=True, exist_ok=True)
        self.entries_path.mkdir(exist_ok=True)
        self.indices_path.mkdir(exist_ok=True)
    
    async def save(self, kb: KnowledgeBase) -> bool:
        """Sauvegarde complète de la KB."""
        metrics = get_metrics_registry() if METRICS_AVAILABLE else None
        backend = "json"  # Current implementation uses JSON
        
        try:
            if metrics:
                with metrics.kb_save_timer(backend):
                    result = await self._do_save(kb)
                    # Update storage size
                    size_bytes = self._calculate_storage_size()
                    metrics.update_kb_storage_size(backend, size_bytes)
                    # Update entries count
                    metrics.update_kb_entries_count(len(kb.entries))
                    return result
            else:
                return await self._do_save(kb)
            
        except Exception as e:
            logger.error(f"Failed to save Knowledge Base: {e}")
            if metrics:
                metrics.record_kb_error("save")
            return False
    
    async def _do_save(self, kb: KnowledgeBase) -> bool:
        """Internal save implementation."""
        # Sauvegarder métadonnées
        metadata = {
            "version": "1.0.0",
            "total_entries": len(kb.entries),
            "statistics": kb.get_statistics(),
        }
        
        metadata_file = self.base_path / "metadata.json"
        with open(metadata_file, 'w', encoding='utf-8') as f:
            json.dump(metadata, f, indent=2, ensure_ascii=False)
        
        # Sauvegarder chaque entrée
        for entry in kb.entries.values():
            await self.save_entry(entry)
        
        # Sauvegarder les indices
        await self._save_indices(kb)
        
        logger.info(f"Saved Knowledge Base with {len(kb.entries)} entries to {self.base_path}")
        return True
    
    def _calculate_storage_size(self) -> int:
        """Calculate total storage size in bytes."""
        total_size = 0
        try:
            for root, dirs, files in os.walk(self.base_path):
                for file in files:
                    file_path = Path(root) / file
                    if file_path.exists():
                        total_size += file_path.stat().st_size
        except Exception as e:
            logger.debug(f"Could not calculate storage size: {e}")
        return total_size
    
    async def load(self) -> Optional[KnowledgeBase]:
        """Charge la KB depuis le disque."""
        metrics = get_metrics_registry() if METRICS_AVAILABLE else None
        backend = "json"
        
        try:
            if metrics:
                with metrics.kb_load_timer(backend):
                    kb = await self._do_load()
                    if kb:
                        # Update entries count
                        metrics.update_kb_entries_count(len(kb.entries))
                        # Update storage size
                        size_bytes = self._calculate_storage_size()
                        metrics.update_kb_storage_size(backend, size_bytes)
                    return kb
            else:
                return await self._do_load()
            
        except Exception as e:
            logger.error(f"Failed to load Knowledge Base: {e}")
            if metrics:
                metrics.record_kb_error("load")
            return None
    
    async def _do_load(self) -> Optional[KnowledgeBase]:
        """Internal load implementation."""
        # Vérifier que le répertoire existe
        metadata_file = self.base_path / "metadata.json"
        if not metadata_file.exists():
            logger.warning(f"No Knowledge Base found at {self.base_path}")
            return None
        
        # Créer nouvelle KB
        kb = KnowledgeBase()
        
        # Charger toutes les entrées
        for entry_file in self.entries_path.glob("*.json"):
            try:
                with open(entry_file, 'r', encoding='utf-8') as f:
                    entry_data = json.load(f)
                
                entry = KnowledgeEntry.from_dict(entry_data)
                kb.add_entry(entry)
                
            except Exception as e:
                logger.error(f"Failed to load entry {entry_file}: {e}")
                continue
        
        logger.info(f"Loaded Knowledge Base with {len(kb.entries)} entries from {self.base_path}")
        return kb
    
    async def save_entry(self, entry: KnowledgeEntry) -> bool:
        """Sauvegarde une entrée individuelle."""
        try:
            entry_file = self.entries_path / f"{entry.id}.json"
            entry_data = entry.to_dict()
            
            with open(entry_file, 'w', encoding='utf-8') as f:
                json.dump(entry_data, f, indent=2, ensure_ascii=False)
            
            return True
            
        except Exception as e:
            logger.error(f"Failed to save entry {entry.id}: {e}")
            return False
    
    async def load_entry(self, entry_id: str) -> Optional[KnowledgeEntry]:
        """Charge une entrée individuelle."""
        try:
            entry_file = self.entries_path / f"{entry_id}.json"
            if not entry_file.exists():
                return None
            
            with open(entry_file, 'r', encoding='utf-8') as f:
                entry_data = json.load(f)
            
            return KnowledgeEntry.from_dict(entry_data)
            
        except Exception as e:
            logger.error(f"Failed to load entry {entry_id}: {e}")
            return None
    
    async def _save_indices(self, kb: KnowledgeBase):
        """Sauvegarde les indices pour recherche rapide."""
        try:
            # Index par domain
            domain_index = {
                domain.value: list(ids)
                for domain, ids in kb._domain_index.items()
            }
            domain_file = self.indices_path / "by_domain.json"
            with open(domain_file, 'w', encoding='utf-8') as f:
                json.dump(domain_index, f, indent=2)
            
            # Index par pattern type
            pattern_index = {
                ptype.value: list(ids)
                for ptype, ids in kb._pattern_index.items()
            }
            pattern_file = self.indices_path / "by_pattern.json"
            with open(pattern_file, 'w', encoding='utf-8') as f:
                json.dump(pattern_index, f, indent=2)
            
            # Index par source
            source_index = {
                source.value: list(ids)
                for source, ids in kb._source_index.items()
            }
            source_file = self.indices_path / "by_source.json"
            with open(source_file, 'w', encoding='utf-8') as f:
                json.dump(source_index, f, indent=2)
            
        except Exception as e:
            logger.error(f"Failed to save indices: {e}")


class HybridStorage(KnowledgeStorage):
    """
    Stockage hybride : Mémoire + Persistant.
    
    - Lecture rapide depuis mémoire
    - Écriture asynchrone sur disque
    - Synchronisation automatique
    """
    
    def __init__(self, persistent_path: Path):
        self.memory = InMemoryStorage()
        self.disk = PersistentStorage(persistent_path)
    
    async def save(self, kb: KnowledgeBase) -> bool:
        """Sauvegarde dans les deux storages."""
        memory_ok = await self.memory.save(kb)
        disk_ok = await self.disk.save(kb)
        return memory_ok and disk_ok
    
    async def load(self) -> Optional[KnowledgeBase]:
        """Charge depuis mémoire ou disque."""
        # Essayer mémoire d'abord
        kb = await self.memory.load()
        if kb:
            return kb
        
        # Fallback disque
        kb = await self.disk.load()
        if kb:
            # Charger en mémoire pour prochaine fois
            await self.memory.save(kb)
        
        return kb
    
    async def save_entry(self, entry: KnowledgeEntry) -> bool:
        """Sauvegarde dans les deux storages."""
        memory_ok = await self.memory.save_entry(entry)
        disk_ok = await self.disk.save_entry(entry)
        return memory_ok and disk_ok
    
    async def load_entry(self, entry_id: str) -> Optional[KnowledgeEntry]:
        """Charge depuis mémoire ou disque."""
        # Essayer mémoire d'abord
        entry = await self.memory.load_entry(entry_id)
        if entry:
            return entry
        
        # Fallback disque
        entry = await self.disk.load_entry(entry_id)
        if entry:
            # Charger en mémoire pour prochaine fois
            await self.memory.save_entry(entry)
        
        return entry


# Factory function pour simplifier l'usage
def create_storage(
    storage_type: str = "hybrid",
    persistent_path: Optional[Path] = None,
) -> KnowledgeStorage:
    """
    Crée un storage selon le type demandé.
    
    Args:
        storage_type: "memory", "persistent", ou "hybrid"
        persistent_path: Chemin pour storage persistant
    
    Returns:
        KnowledgeStorage instance
    """
    if persistent_path is None:
        persistent_path = Path("knowledge_base")
    
    if storage_type == "memory":
        return InMemoryStorage()
    elif storage_type == "persistent":
        return PersistentStorage(persistent_path)
    elif storage_type == "hybrid":
        return HybridStorage(persistent_path)
    else:
        raise ValueError(f"Unknown storage type: {storage_type}")

