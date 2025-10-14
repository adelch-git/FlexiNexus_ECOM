"""
Consensus Engine - Hybrid Mapping Decision System.

THE BREAKTHROUGH: Fusion intelligente Deterministic + Neural + LLM avec abstain logic.

Components:
- HybridConsensusEngine: Orchestrateur principal
- ConsensusConfig: Configuration pondérations par API/version
- ConsensusResult: Résultat avec score, décision, explainability
"""

from .hybrid_engine import (
    HybridConsensusEngine,
    ConsensusConfig,
    ConsensusResult,
    ConsensusDecision,
    ConsensusSource,
    SourceScore,
    create_consensus_engine,
)
from .config_loader import load_consensus_config, get_api_config

__all__ = [
    "HybridConsensusEngine",
    "ConsensusConfig",
    "ConsensusResult",
    "ConsensusDecision",
    "ConsensusSource",
    "SourceScore",
    "create_consensus_engine",
    "load_consensus_config",
    "get_api_config",
]
