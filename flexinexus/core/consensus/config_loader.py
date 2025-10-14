"""
Consensus Configuration Loader.

Load API-specific consensus configurations from YAML files with
fallback to defaults.

Structure:
    config/consensus/
    ├── default.yml
    ├── shopify_2024_01.yml
    ├── stripe_v3.yml
    ├── github_v3.yml
    └── ebay_v1.yml
"""

import logging
from pathlib import Path
from typing import Optional, Dict, Any

import yaml
from pydantic import ValidationError

from .hybrid_engine import ConsensusConfig

logger = logging.getLogger(__name__)


# ============================================================================
# DEFAULT CONFIGURATIONS
# ============================================================================

DEFAULT_CONFIGS: Dict[str, Dict[str, Any]] = {
    "default": {
        "weight_deterministic": 0.6,
        "weight_neural": 0.3,
        "weight_llm": 0.1,
        "threshold_accept": 0.85,
        "threshold_abstain": 0.70,
        "enable_neural": True,
        "enable_llm": True
    },
    "shopify": {
        # Shopify: excellent deterministic rules, neural helps variants
        "weight_deterministic": 0.7,
        "weight_neural": 0.25,
        "weight_llm": 0.05,
        "threshold_accept": 0.90,  # High confidence required
        "threshold_abstain": 0.75,
        "enable_neural": True,
        "enable_llm": True
    },
    "stripe": {
        # Stripe: very stable API, deterministic dominant
        "weight_deterministic": 0.8,
        "weight_neural": 0.15,
        "weight_llm": 0.05,
        "threshold_accept": 0.92,  # Financial data: high bar
        "threshold_abstain": 0.80,
        "enable_neural": True,
        "enable_llm": False  # Not needed for well-structured finance API
    },
    "github": {
        # GitHub: complex relationships, neural helps
        "weight_deterministic": 0.55,
        "weight_neural": 0.35,
        "weight_llm": 0.10,
        "threshold_accept": 0.85,
        "threshold_abstain": 0.70,
        "enable_neural": True,
        "enable_llm": True
    },
    "ebay": {
        # eBay: messy API, need all sources
        "weight_deterministic": 0.50,
        "weight_neural": 0.35,
        "weight_llm": 0.15,  # LLM helps with ambiguous fields
        "threshold_accept": 0.82,
        "threshold_abstain": 0.65,  # Lower bar, iterate faster
        "enable_neural": True,
        "enable_llm": True
    }
}


# ============================================================================
# CONFIG LOADER
# ============================================================================

def load_consensus_config(
    api_name: Optional[str] = None,
    api_version: Optional[str] = None,
    config_dir: Optional[Path] = None
) -> ConsensusConfig:
    """
    Load consensus configuration for API with fallback chain.

    Fallback order:
    1. config/consensus/{api_name}_{api_version}.yml
    2. config/consensus/{api_name}.yml
    3. DEFAULT_CONFIGS[api_name]
    4. DEFAULT_CONFIGS["default"]

    Args:
        api_name: API name (e.g., 'shopify', 'stripe')
        api_version: API version (e.g., '2024-01', 'v3')
        config_dir: Custom config directory (default: config/consensus/)

    Returns:
        ConsensusConfig with loaded or default settings
    """
    if config_dir is None:
        config_dir = Path(__file__).parent.parent.parent.parent / "config" / "consensus"

    # Try loading from YAML files
    config_dict = _try_load_yaml_config(api_name, api_version, config_dir)

    # Fallback to hardcoded defaults
    if config_dict is None:
        config_dict = _get_default_config(api_name)

    # Add API metadata
    config_dict["api_name"] = api_name
    config_dict["api_version"] = api_version

    # Validate and create Pydantic model
    try:
        config = ConsensusConfig(**config_dict)
        logger.info(
            f"✅ Loaded consensus config for {api_name or 'default'}: "
            f"weights=[det={config.weight_deterministic:.2f}, "
            f"neural={config.weight_neural:.2f}, llm={config.weight_llm:.2f}]"
        )
        return config
    except ValidationError as e:
        logger.error(f"❌ Invalid consensus config: {e}")
        # Fallback to absolute default
        return ConsensusConfig(api_name=api_name, api_version=api_version)


def _try_load_yaml_config(
    api_name: Optional[str],
    api_version: Optional[str],
    config_dir: Path
) -> Optional[Dict[str, Any]]:
    """Try loading config from YAML files with fallback chain."""
    if not config_dir.exists():
        logger.debug(f"Config directory not found: {config_dir}")
        return None

    # Priority 1: {api_name}_{api_version}.yml
    if api_name and api_version:
        # Normalize version (remove 'v' prefix, replace '/' with '_')
        version_normalized = api_version.lstrip('v').replace('/', '_').replace('.', '_')
        config_file = config_dir / f"{api_name}_{version_normalized}.yml"

        if config_file.exists():
            return _load_yaml_file(config_file)

    # Priority 2: {api_name}.yml
    if api_name:
        config_file = config_dir / f"{api_name}.yml"
        if config_file.exists():
            return _load_yaml_file(config_file)

    # Priority 3: default.yml
    default_file = config_dir / "default.yml"
    if default_file.exists():
        return _load_yaml_file(default_file)

    return None


def _load_yaml_file(file_path: Path) -> Optional[Dict[str, Any]]:
    """Load YAML file safely."""
    try:
        with open(file_path, 'r', encoding='utf-8') as f:
            data = yaml.safe_load(f)
        logger.info(f"📄 Loaded config from {file_path}")
        return data
    except Exception as e:
        logger.error(f"❌ Failed to load {file_path}: {e}")
        return None


def _get_default_config(api_name: Optional[str]) -> Dict[str, Any]:
    """Get hardcoded default configuration."""
    if api_name and api_name.lower() in DEFAULT_CONFIGS:
        config = DEFAULT_CONFIGS[api_name.lower()].copy()
        logger.info(f"📦 Using hardcoded config for {api_name}")
        return config
    else:
        config = DEFAULT_CONFIGS["default"].copy()
        logger.info("📦 Using default consensus config")
        return config


# ============================================================================
# HELPERS
# ============================================================================

def get_api_config(api_name: str) -> Dict[str, Any]:
    """
    Get consensus configuration dict for API.

    Useful for inspection and debugging.
    """
    return _get_default_config(api_name)


def list_available_configs(config_dir: Optional[Path] = None) -> Dict[str, str]:
    """
    List all available consensus configurations.

    Returns:
        Dict of {config_name: source} (e.g., {"shopify": "yaml_file", "stripe": "hardcoded"})
    """
    configs = {}

    # Check YAML files
    if config_dir is None:
        config_dir = Path(__file__).parent.parent.parent.parent / "config" / "consensus"

    if config_dir.exists():
        for yaml_file in config_dir.glob("*.yml"):
            config_name = yaml_file.stem
            configs[config_name] = f"yaml:{yaml_file}"

    # Add hardcoded configs
    for name in DEFAULT_CONFIGS.keys():
        if name not in configs:
            configs[name] = "hardcoded"

    return configs
