"""
Advanced Configuration Manager with Hydra Integration

Provides dynamic configuration management, environment-specific overrides,
and validation for ML workflows.
"""

from __future__ import annotations

import os
import yaml
import json
from pathlib import Path
from typing import Dict, Any, Optional, Union, List
import logging
from dataclasses import asdict
from functools import lru_cache

from hydra import compose, initialize_config_dir
from hydra.core.global_hydra import GlobalHydra
from omegaconf import DictConfig, OmegaConf

from .ml_config import MLConfig, get_config as get_predefined_config

logger = logging.getLogger(__name__)


class ConfigManager:
    """
    Advanced configuration manager with Hydra integration.

    Features:
    - Hierarchical configuration composition
    - Environment-specific overrides
    - Runtime configuration validation
    - Configuration versioning and tracking
    - Hot reloading in development
    """

    def __init__(
        self,
        config_dir: Optional[str] = None,
        config_name: str = "config",
        version_dir: str = "1.1"
    ):
        self.config_dir = Path(config_dir) if config_dir else Path("conf")
        self.config_name = config_name
        self.version_dir = version_dir

        # Ensure config directory structure exists
        self._setup_config_structure()

        # Initialize Hydra
        self._initialize_hydra()

        # Track loaded configurations
        self._config_cache: Dict[str, MLConfig] = {}
        self._config_history: List[Dict[str, Any]] = []

    def _setup_config_structure(self):
        """Create necessary configuration directory structure."""
        base_dirs = [
            self.config_dir,
            self.config_dir / "model",
            self.config_dir / "training",
            self.config_dir / "data",
            self.config_dir / "inference",
            self.config_dir / "experiment",
            self.config_dir / "environment",
            self.config_dir / "overrides"
        ]

        for dir_path in base_dirs:
            dir_path.mkdir(parents=True, exist_ok=True)

        # Create default configuration files if they don't exist
        self._create_default_configs()

    def _create_default_configs(self):
        """Create default configuration files."""
        # Main config file
        main_config_path = self.config_dir / f"{self.config_name}.yaml"
        if not main_config_path.exists():
            main_config = {
                "defaults": [
                    "model: neural_ontology",
                    "training: base",
                    "data: standard",
                    "inference: default",
                    "experiment: basic",
                    "_self_"
                ],
                "environment": "development",
                "debug": True,
                "hydra": {
                    "run": {"dir": "outputs/${now:%Y-%m-%d}/${now:%H-%M-%S}"},
                    "sweep": {"dir": "multirun/${now:%Y-%m-%d}/${now:%H-%M-%S}"}
                }
            }
            self._save_yaml(main_config_path, main_config)

        # Model configurations
        model_configs = {
            "neural_ontology.yaml": {
                "architecture": "neural_ontology",
                "embedding_dim": 768,
                "hidden_dim": 512,
                "output_dim": 256,
                "num_gnn_layers": 4,
                "num_transformer_layers": 6,
                "num_concept_types": 15,
                "num_relation_types": 25,
                "dropout_rate": 0.1,
                "use_attention": True,
                "compile_model": False
            },
            "small.yaml": {
                "architecture": "neural_ontology",
                "embedding_dim": 256,
                "hidden_dim": 128,
                "output_dim": 64,
                "num_gnn_layers": 2,
                "num_transformer_layers": 4,
                "compile_model": False
            },
            "large.yaml": {
                "architecture": "neural_ontology",
                "embedding_dim": 1024,
                "hidden_dim": 768,
                "output_dim": 512,
                "num_gnn_layers": 6,
                "num_transformer_layers": 8,
                "compile_model": True
            }
        }

        for filename, config in model_configs.items():
            config_path = self.config_dir / "model" / filename
            if not config_path.exists():
                self._save_yaml(config_path, config)

        # Training configurations
        training_configs = {
            "base.yaml": {
                "batch_size": 32,
                "max_epochs": 100,
                "learning_rate": 2e-4,
                "optimizer": "adamw",
                "scheduler": "cosine",
                "precision": 16,
                "strategy": "ddp",
                "monitor_metric": "val_ontology_quality",
                "patience": 15
            },
            "fast.yaml": {
                "batch_size": 64,
                "max_epochs": 50,
                "learning_rate": 5e-4,
                "fast_dev_run": False,
                "val_check_interval": 0.5
            },
            "research.yaml": {
                "batch_size": 16,
                "max_epochs": 200,
                "learning_rate": 1e-4,
                "use_ema": True,
                "use_swa": True,
                "track_grad_norm": 2
            }
        }

        for filename, config in training_configs.items():
            config_path = self.config_dir / "training" / filename
            if not config_path.exists():
                self._save_yaml(config_path, config)

        # Environment-specific configurations
        env_configs = {
            "development.yaml": {
                "debug": True,
                "log_level": "DEBUG",
                "training": {
                    "fast_dev_run": False,
                    "max_epochs": 10,
                    "num_workers": 2
                },
                "experiment": {
                    "wandb_mode": "offline"
                }
            },
            "production.yaml": {
                "debug": False,
                "log_level": "INFO",
                "training": {
                    "precision": 16,
                    "compile_model": True,
                    "num_workers": 8
                },
                "inference": {
                    "quantize": True,
                    "optimize_for_inference": True
                }
            },
            "testing.yaml": {
                "debug": True,
                "training": {
                    "fast_dev_run": True,
                    "max_epochs": 2,
                    "limit_val_batches": 10
                }
            }
        }

        for filename, config in env_configs.items():
            config_path = self.config_dir / "environment" / filename
            if not config_path.exists():
                self._save_yaml(config_path, config)

    def _initialize_hydra(self):
        """Initialize Hydra configuration system."""
        try:
            # Clear any existing Hydra instance
            if GlobalHydra().is_initialized():
                GlobalHydra.instance().clear()

            # Initialize with config directory
            initialize_config_dir(
                config_dir=str(self.config_dir.absolute()),
                version_base=self.version_dir
            )
            logger.info(f"Hydra initialized with config dir: {self.config_dir}")

        except Exception as e:
            logger.error(f"Failed to initialize Hydra: {e}")
            raise

    def load_config(
        self,
        config_name: Optional[str] = None,
        overrides: Optional[List[str]] = None,
        environment: Optional[str] = None
    ) -> MLConfig:
        """
        Load configuration with optional overrides.

        Args:
            config_name: Name of the configuration to load
            overrides: List of override strings (e.g., ["model.embedding_dim=512"])
            environment: Environment name (development, production, testing)

        Returns:
            Loaded and validated MLConfig
        """
        config_name = config_name or self.config_name
        overrides = overrides or []

        # Add environment override if specified
        if environment:
            overrides.append(f"+environment={environment}")

        try:
            # Compose configuration using Hydra
            hydra_config = compose(
                config_name=config_name,
                overrides=overrides,
                return_hydra_config=False
            )

            # Convert to MLConfig
            ml_config = self._hydra_to_mlconfig(hydra_config)

            # Validate configuration
            issues = ml_config.validate()
            if issues:
                logger.warning(f"Configuration validation issues: {issues}")

            # Cache configuration
            cache_key = f"{config_name}:{environment}:{hash(str(overrides))}"
            self._config_cache[cache_key] = ml_config

            # Track configuration history
            self._config_history.append({
                "config_name": config_name,
                "environment": environment,
                "overrides": overrides,
                "timestamp": self._get_timestamp()
            })

            logger.info(f"Configuration loaded: {config_name} (env: {environment})")
            return ml_config

        except Exception as e:
            logger.error(f"Failed to load configuration {config_name}: {e}")
            # Fallback to predefined configuration
            return get_predefined_config("development")

    def _hydra_to_mlconfig(self, hydra_config: DictConfig) -> MLConfig:
        """Convert Hydra DictConfig to MLConfig."""
        # Convert to regular dict
        config_dict = OmegaConf.to_container(hydra_config, resolve=True)

        # Create MLConfig from dict
        return MLConfig.from_dict(config_dict)

    def save_config(
        self,
        config: MLConfig,
        name: str,
        description: Optional[str] = None
    ) -> str:
        """
        Save configuration to file.

        Args:
            config: MLConfig to save
            name: Configuration name
            description: Optional description

        Returns:
            Path to saved configuration file
        """
        config_dict = config.to_dict()

        # Add metadata
        config_dict["_metadata"] = {
            "name": name,
            "description": description,
            "timestamp": self._get_timestamp(),
            "version": "1.0"
        }

        # Save to file
        output_path = self.config_dir / "saved" / f"{name}.yaml"
        output_path.parent.mkdir(exist_ok=True)

        self._save_yaml(output_path, config_dict)
        logger.info(f"Configuration saved to: {output_path}")

        return str(output_path)

    def create_experiment_config(
        self,
        base_config: str = "base",
        experiment_name: str = "experiment",
        **overrides
    ) -> MLConfig:
        """
        Create configuration for a specific experiment.

        Args:
            base_config: Base configuration name
            experiment_name: Experiment identifier
            **overrides: Configuration overrides

        Returns:
            Experiment-specific MLConfig
        """
        # Convert overrides to Hydra format
        override_list = []
        for key, value in overrides.items():
            override_list.append(f"{key}={value}")

        # Add experiment-specific settings
        override_list.extend([
            f"experiment.experiment_name={experiment_name}",
            f"experiment.run_name={experiment_name}_{self._get_timestamp()}"
        ])

        return self.load_config(
            config_name=base_config,
            overrides=override_list
        )

    def get_best_config_for_task(
        self,
        task_type: str,
        resource_constraints: Optional[Dict[str, Any]] = None
    ) -> MLConfig:
        """
        Get optimized configuration for specific task and constraints.

        Args:
            task_type: Type of task (training, inference, evaluation)
            resource_constraints: Resource limitations (memory, compute, time)

        Returns:
            Optimized MLConfig for the task
        """
        constraints = resource_constraints or {}

        # Select base configuration based on constraints
        if constraints.get("memory_gb", float("inf")) < 8:
            base_config = "small"
        elif constraints.get("training_time_hours", float("inf")) < 1:
            base_config = "fast"
        else:
            base_config = "base"

        # Task-specific optimizations
        overrides = []

        if task_type == "inference":
            overrides.extend([
                "inference.optimize_for_inference=true",
                "inference.use_mixed_precision=true",
                "training.compile_model=true"
            ])
        elif task_type == "evaluation":
            overrides.extend([
                "training.precision=32",
                "data.num_workers=1"
            ])

        # Apply resource constraints
        if "max_batch_size" in constraints:
            overrides.append(f"training.batch_size={constraints['max_batch_size']}")

        return self.load_config(
            config_name=base_config,
            overrides=overrides
        )

    def validate_environment_config(self, environment: str) -> List[str]:
        """
        Validate configuration for specific environment.

        Args:
            environment: Environment name

        Returns:
            List of validation issues
        """
        issues = []

        try:
            config = self.load_config(environment=environment)

            # Environment-specific validations
            if environment == "production":
                if config.debug:
                    issues.append("Debug mode should be disabled in production")

                if config.training.fast_dev_run:
                    issues.append("Fast dev run should be disabled in production")

                if not config.inference.optimize_for_inference:
                    issues.append("Inference optimization should be enabled in production")

            elif environment == "development":
                if config.training.max_epochs > 20:
                    issues.append("Consider reducing max_epochs for development")

        except Exception as e:
            issues.append(f"Failed to load {environment} configuration: {e}")

        return issues

    def get_config_diff(self, config1: MLConfig, config2: MLConfig) -> Dict[str, Any]:
        """
        Compare two configurations and return differences.

        Args:
            config1: First configuration
            config2: Second configuration

        Returns:
            Dictionary of differences
        """
        dict1 = config1.to_dict()
        dict2 = config2.to_dict()

        return self._deep_diff(dict1, dict2)

    def _deep_diff(self, dict1: Dict, dict2: Dict, prefix: str = "") -> Dict[str, Any]:
        """Recursively find differences between dictionaries."""
        diff = {}

        all_keys = set(dict1.keys()) | set(dict2.keys())

        for key in all_keys:
            current_key = f"{prefix}.{key}" if prefix else key

            if key not in dict1:
                diff[current_key] = {"added": dict2[key]}
            elif key not in dict2:
                diff[current_key] = {"removed": dict1[key]}
            elif dict1[key] != dict2[key]:
                if isinstance(dict1[key], dict) and isinstance(dict2[key], dict):
                    nested_diff = self._deep_diff(dict1[key], dict2[key], current_key)
                    if nested_diff:
                        diff.update(nested_diff)
                else:
                    diff[current_key] = {
                        "old": dict1[key],
                        "new": dict2[key]
                    }

        return diff

    def _save_yaml(self, path: Path, data: Dict[str, Any]):
        """Save data to YAML file."""
        with open(path, 'w', encoding='utf-8') as f:
            yaml.dump(data, f, default_flow_style=False, sort_keys=False)

    def _get_timestamp(self) -> str:
        """Get current timestamp string."""
        from datetime import datetime
        return datetime.now().isoformat()

    def list_available_configs(self) -> Dict[str, List[str]]:
        """List all available configurations by category."""
        configs = {
            "main": [],
            "model": [],
            "training": [],
            "environment": []
        }

        # Scan configuration directories
        for category in configs.keys():
            if category == "main":
                config_dir = self.config_dir
                pattern = "*.yaml"
            else:
                config_dir = self.config_dir / category
                pattern = "*.yaml"

            if config_dir.exists():
                for config_file in config_dir.glob(pattern):
                    configs[category].append(config_file.stem)

        return configs

    def __enter__(self):
        """Context manager entry."""
        return self

    def __exit__(self, exc_type, exc_val, exc_tb):
        """Context manager exit."""
        # Clean up Hydra if needed
        if GlobalHydra().is_initialized():
            GlobalHydra.instance().clear()


# Global configuration manager instance
_config_manager: Optional[ConfigManager] = None


@lru_cache(maxsize=128)
def get_ml_config(
    config_name: str = "config",
    environment: Optional[str] = None,
    overrides: Optional[tuple] = None
) -> MLConfig:
    """
    Get ML configuration with caching.

    Args:
        config_name: Configuration name
        environment: Environment override
        overrides: Configuration overrides (as tuple for caching)

    Returns:
        MLConfig instance
    """
    global _config_manager

    if _config_manager is None:
        _config_manager = ConfigManager()

    override_list = list(overrides) if overrides else None
    return _config_manager.load_config(
        config_name=config_name,
        environment=environment,
        overrides=override_list
    )


def setup_config_manager(config_dir: Optional[str] = None) -> ConfigManager:
    """
    Setup global configuration manager.

    Args:
        config_dir: Configuration directory path

    Returns:
        ConfigManager instance
    """
    global _config_manager
    _config_manager = ConfigManager(config_dir)
    return _config_manager


__all__ = [
    "ConfigManager",
    "get_ml_config",
    "setup_config_manager"
]