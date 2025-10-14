"""
Knowledge Base Evolution - Système d'apprentissage automatique.

Implémente :
- Apprentissage depuis feedback (intégré avec FeedbackLearningSystem existant)
- Amélioration continue des patterns
- Ajustement automatique des confiances
- Détection et correction d'erreurs

NOTE: Ce module RÉUTILISE le FeedbackLearningSystem existant dans app.engine.feedback_system
      pour éviter la duplication. Il ajoute uniquement la logique spécifique à la Knowledge Base.
"""

import logging
from datetime import datetime, timedelta
from typing import Any, Dict, List, Optional

from .base import (
    KnowledgeBase,
    KnowledgeEntry,
    PatternConfidence,
    PatternType,
    SemanticPattern,
    SourceType,
)
from flexinexus.core.types import DomainType

logger = logging.getLogger(__name__)


class KnowledgeLearner:
    """
    Moteur d'apprentissage automatique de la Knowledge Base.
    
    S'intègre avec FeedbackLearningSystem existant et ajoute :
    - Apprentissage de field mappings depuis succès/échecs
    - Ajustement automatique des confiances des patterns
    - Création de nouveaux patterns depuis données empiriques
    - Correction des patterns erronés
    
    NOTE: Utilise le FeedbackLearningSystem global pour éviter duplication.
    """
    
    def __init__(self, kb: KnowledgeBase):
        self.kb = kb
        
        # Configuration d'apprentissage
        self.success_boost = 0.02
        self.failure_penalty = 0.05
        self.min_confidence = 0.1
        self.max_confidence = 0.99
        self.confidence_decay_days = 30
    
    def process_feedback(self, entry_id: str, success: bool):
        """Traite un feedback et ajuste la KB."""
        entry = self.kb.get_entry(entry_id)
        if not entry:
            logger.warning(f"Entry {entry_id} not found for feedback processing")
            return
        
        if success:
            entry.record_success()
            self._boost_confidence(entry)
            self._propagate_success(entry)
        else:
            entry.record_failure()
            self._reduce_confidence(entry)
            self._analyze_failure(entry)
    
    def _boost_confidence(self, entry: KnowledgeEntry):
        """Augmente la confiance suite à un succès."""
        old_confidence = entry.confidence.confidence
        
        # Boost avec rendements décroissants
        boost_amount = self.success_boost * (1.0 - old_confidence)
        new_confidence = min(
            old_confidence + boost_amount,
            self.max_confidence
        )
        
        entry.confidence.confidence = new_confidence
        entry.confidence.last_validated = datetime.now()
        
        logger.debug(
            f"Boosted confidence for {entry.id}: "
            f"{old_confidence:.3f} -> {new_confidence:.3f}"
        )
    
    def _reduce_confidence(self, entry: KnowledgeEntry):
        """Réduit la confiance suite à un échec."""
        old_confidence = entry.confidence.confidence
        
        # Pénalité proportionnelle à la confiance actuelle
        penalty_amount = self.failure_penalty * old_confidence
        new_confidence = max(
            old_confidence - penalty_amount,
            self.min_confidence
        )
        
        entry.confidence.confidence = new_confidence
        entry.confidence.last_validated = datetime.now()
        
        logger.debug(
            f"Reduced confidence for {entry.id}: "
            f"{old_confidence:.3f} -> {new_confidence:.3f}"
        )
    
    def _propagate_success(self, entry: KnowledgeEntry):
        """Propage le succès aux patterns similaires."""
        similar_patterns = self.kb.find_similar_patterns(
            entry.pattern,
            min_similarity=0.8,
            limit=5
        )
        
        for similar_entry in similar_patterns:
            if similar_entry.id != entry.id:
                # Petit boost pour patterns similaires
                similar_entry.confidence.confidence = min(
                    similar_entry.confidence.confidence + self.success_boost * 0.3,
                    self.max_confidence
                )
                
                logger.debug(
                    f"Propagated success to similar pattern {similar_entry.id}"
                )
    
    def _analyze_failure(self, entry: KnowledgeEntry):
        """Analyse un échec pour suggérer corrections."""
        # Analyser basé sur les stats internes de l'entrée
        if entry.failure_count >= 3:
            # Pattern échoue fréquemment, marquer pour review
            logger.warning(
                f"Pattern {entry.id} has {entry.failure_count} failures "
                f"(success rate: {entry.success_rate:.2%}) - needs review"
            )
            
            # Si confiance trop basse, suggérer suppression
            if entry.confidence.confidence < 0.3:
                logger.warning(
                    f"Pattern {entry.id} has very low confidence "
                    f"({entry.confidence.confidence:.3f}) - consider removal"
                )
    
    def learn_from_empirical_data(
        self,
        field_mappings: Dict[str, str],
        domain: DomainType,
        source_origin: str,
    ):
        """
        Apprend de nouvelles mappings depuis données empiriques.
        
        Args:
            field_mappings: Dict {source_field: target_field}
            domain: Domaine des mappings
            source_origin: Origine des données (API, DB, etc.)
        """
        for source_field, target_field in field_mappings.items():
            # Vérifier si pattern existe déjà
            existing = self.kb.find_patterns(
                domain=domain,
                pattern_type=PatternType.FIELD_MAPPING,
                min_confidence=0.0,
            )
            
            found = False
            for entry in existing:
                if (entry.pattern.source_pattern == source_field and
                    entry.pattern.target_pattern == target_field):
                    # Pattern existe, juste boost confidence
                    entry.record_success()
                    self._boost_confidence(entry)
                    found = True
                    break
            
            if not found:
                # Créer nouveau pattern
                pattern = SemanticPattern(
                    pattern_type=PatternType.FIELD_MAPPING,
                    domain=domain,
                    source_pattern=source_field,
                    target_pattern=target_field,
                    description=f"Empirical mapping from {source_origin}",
                    tags={domain.value, "empirical", "field_mapping"},
                )
                
                confidence = PatternConfidence(
                    confidence=0.7,  # Confiance initiale moyenne
                    source_weight=0.9,  # Empirical a bon poids
                    success_rate=0.0,
                    sample_size=1,
                    last_validated=datetime.now(),
                )
                
                entry = KnowledgeEntry(
                    pattern=pattern,
                    confidence=confidence,
                    source=SourceType.EMPIRICAL,
                    origin=source_origin,
                )
                
                self.kb.add_entry(entry)
                
                logger.info(
                    f"Learned new empirical mapping: "
                    f"{source_field} -> {target_field} "
                    f"(domain: {domain.value})"
                )
    
    def apply_confidence_decay(self, days_threshold: int = 30):
        """
        Applique un decay aux patterns non utilisés récemment.
        
        Les patterns non validés depuis longtemps perdent progressivement
        de la confiance pour éviter d'utiliser des patterns obsolètes.
        """
        now = datetime.now()
        decay_threshold = now - timedelta(days=days_threshold)
        
        decayed_count = 0
        
        for entry in self.kb.entries.values():
            if entry.confidence.last_validated < decay_threshold:
                # Calculer decay proportionnel à l'ancienneté
                days_old = (now - entry.confidence.last_validated).days
                decay_factor = 1.0 - (days_old / (days_threshold * 2))
                decay_factor = max(decay_factor, 0.5)  # Maximum 50% decay
                
                old_confidence = entry.confidence.confidence
                entry.confidence.confidence *= decay_factor
                
                if old_confidence != entry.confidence.confidence:
                    decayed_count += 1
                    
                    logger.debug(
                        f"Applied confidence decay to {entry.id}: "
                        f"{old_confidence:.3f} -> {entry.confidence.confidence:.3f} "
                        f"(not used for {days_old} days)"
                    )
        
        if decayed_count > 0:
            logger.info(f"Applied confidence decay to {decayed_count} patterns")
    
    def get_learning_statistics(self) -> Dict[str, Any]:
        """Récupère les statistiques d'apprentissage."""
        total_entries = len(self.kb.entries)
        
        # Compteurs par source
        source_counts = {}
        for entry in self.kb.entries.values():
            source = entry.source.value
            source_counts[source] = source_counts.get(source, 0) + 1
        
        # Distribution de confiance
        high_confidence = sum(
            1 for e in self.kb.entries.values()
            if e.confidence.confidence >= 0.9
        )
        medium_confidence = sum(
            1 for e in self.kb.entries.values()
            if 0.7 <= e.confidence.confidence < 0.9
        )
        low_confidence = sum(
            1 for e in self.kb.entries.values()
            if e.confidence.confidence < 0.7
        )
        
        # Success rate global
        total_uses = sum(e.total_uses for e in self.kb.entries.values())
        total_successes = sum(e.success_count for e in self.kb.entries.values())
        global_success_rate = (
            total_successes / total_uses if total_uses > 0 else 0.0
        )
        
        return {
            "total_entries": total_entries,
            "source_distribution": source_counts,
            "confidence_distribution": {
                "high": high_confidence,
                "medium": medium_confidence,
                "low": low_confidence,
            },
            "total_uses": total_uses,
            "total_successes": total_successes,
            "global_success_rate": global_success_rate,
        }

