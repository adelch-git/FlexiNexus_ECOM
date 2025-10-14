"""
Comprehensive ML Configuration Classes

Type-safe configuration management for all ML components with validation,
environment-specific overrides, and production-ready defaults.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union
from pathlib import Path
import os
from enum import Enum


class ModelArchitecture(str, Enum):
    """Supported model architectures."""
    NEURAL_ONTOLOGY = "neural_ontology"
    TRANSFORMER_ENCODER = "transformer_encoder"
    GRAPH_SAGE = "graph_sage"
    GRAPH_ATTENTION = "graph_attention"
    HYBRID_GNN = "hybrid_gnn"


class OptimizerType(str, Enum):
    """Supported optimizers."""
    ADAMW = "adamw"
    ADAM = "adam"
    SGD = "sgd"
    RMSPROP = "rmsprop"
    ADAGRAD = "adagrad"


class SchedulerType(str, Enum):
    """Supported learning rate schedulers."""
    COSINE = "cosine"
    LINEAR = "linear"
    EXPONENTIAL = "exponential"
    POLYNOMIAL = "polynomial"
    REDUCE_ON_PLATEAU = "reduce_on_plateau"
    CYCLIC = "cyclic"


class DataSourceType(str, Enum):
    """Supported data source types."""
    LOCAL_FILES = "local_files"
    API_REGISTRY = "api_registry"
    REMOTE_STORAGE = "remote_storage"
    DATABASE = "database"
    STREAMING = "streaming"


@dataclass
class ModelConfig:
    """Configuration for model architecture and parameters."""

    # Architecture
    architecture: ModelArchitecture = ModelArchitecture.NEURAL_ONTOLOGY

    # Embedding dimensions
    vocab_size: int = 50000
    embedding_dim: int = 768
    hidden_dim: int = 512
    output_dim: int = 256

    # Graph Neural Network
    num_gnn_layers: int = 4
    gnn_heads: int = 8
    gnn_dropout: float = 0.1

    # Transformer components
    num_transformer_layers: int = 6
    transformer_heads: int = 12
    transformer_dropout: float = 0.1

    # Classification heads
    num_concept_types: int = 15
    num_relation_types: int = 25
    num_domains: int = 20

    # Advanced features
    use_attention: bool = True
    use_residual_connections: bool = True
    use_layer_norm: bool = True
    activation_function: str = "gelu"

    # Regularization
    dropout_rate: float = 0.1
    weight_decay: float = 1e-5
    label_smoothing: float = 0.1

    # Model compilation (PyTorch 2.0+)
    compile_model: bool = False
    compile_mode: str = "default"  # default, reduce-overhead, max-autotune

    def __post_init__(self):
        """Validate configuration after initialization."""
        if self.embedding_dim % self.transformer_heads != 0:
            raise ValueError("embedding_dim must be divisible by transformer_heads")

        if self.hidden_dim % self.gnn_heads != 0:
            raise ValueError("hidden_dim must be divisible by gnn_heads")


@dataclass
class TrainingConfig:
    """Configuration for training process and hyperparameters."""

    # Basic training parameters
    batch_size: int = 32
    max_epochs: int = 100
    learning_rate: float = 2e-4
    warmup_steps: int = 1000

    # Optimization
    optimizer: OptimizerType = OptimizerType.ADAMW
    scheduler: SchedulerType = SchedulerType.COSINE
    beta1: float = 0.9
    beta2: float = 0.999
    epsilon: float = 1e-8

    # Gradient handling
    gradient_clip_val: float = 1.0
    gradient_clip_algorithm: str = "norm"  # norm, value
    accumulate_grad_batches: int = 1

    # Mixed precision training
    precision: Union[int, str] = 16  # 16, 32, "bf16"
    amp_backend: str = "native"  # native, apex

    # Distributed training
    strategy: str = "ddp"  # ddp, ddp_spawn, deepspeed, fsdp
    devices: Union[int, List[int], str] = "auto"
    num_nodes: int = 1
    sync_batchnorm: bool = True

    # Checkpointing and monitoring
    save_top_k: int = 3
    monitor_metric: str = "val_ontology_quality"
    mode: str = "max"  # max, min
    save_last: bool = True

    # Early stopping
    patience: int = 15
    min_delta: float = 0.001
    check_finite: bool = True

    # Validation and testing
    val_check_interval: Union[int, float] = 1.0
    check_val_every_n_epoch: int = 1
    limit_val_batches: Union[int, float] = 1.0
    limit_test_batches: Union[int, float] = 1.0

    # Debugging and profiling
    fast_dev_run: bool = False
    overfit_batches: Union[int, float] = 0.0
    track_grad_norm: int = -1
    detect_anomaly: bool = False

    # Reproducibility
    seed: int = 42
    deterministic: bool = False
    benchmark: bool = True

    # Advanced features
    use_ema: bool = False  # Exponential Moving Average
    ema_decay: float = 0.999
    use_swa: bool = False  # Stochastic Weight Averaging
    swa_start: int = 80
    swa_freq: int = 5


@dataclass
class DataConfig:
    """Configuration for data loading and preprocessing."""

    # Data sources
    data_sources: List[str] = field(default_factory=lambda: [
        "data/api_specs",
        "data/public_apis"
    ])
    source_types: List[DataSourceType] = field(default_factory=lambda: [
        DataSourceType.LOCAL_FILES
    ])

    # Data processing
    max_sequence_length: int = 512
    tokenizer_name: str = "sentence-transformers/all-MiniLM-L6-v2"
    tokenizer_cache_dir: Optional[str] = None

    # Dataset splits
    train_split: float = 0.8
    val_split: float = 0.1
    test_split: float = 0.1
    stratify_by: Optional[str] = "domain"

    # Data loading
    num_workers: int = 4
    pin_memory: bool = True
    persistent_workers: bool = True
    prefetch_factor: int = 2

    # Data augmentation
    augment_data: bool = True
    augmentation_probability: float = 0.3
    synonym_replacement: bool = True
    random_insertion: bool = True
    random_swap: bool = True
    random_deletion: bool = False

    # Filtering and quality control
    min_concepts_per_spec: int = 3
    max_concepts_per_spec: int = 1000
    min_quality_score: float = 0.3
    remove_duplicates: bool = True

    # Domain balancing
    balance_domains: bool = True
    max_samples_per_domain: Optional[int] = 10000
    min_samples_per_domain: int = 100

    # Caching
    cache_processed_data: bool = True
    cache_dir: str = "data/cache"
    force_refresh_cache: bool = False

    # Advanced preprocessing
    extract_semantic_features: bool = True
    build_knowledge_graph: bool = True
    compute_graph_metrics: bool = True


@dataclass
class InferenceConfig:
    """Configuration for model inference and serving."""

    # Model serving
    model_format: str = "pytorch"  # pytorch, onnx, torchscript, tensorrt
    device: str = "auto"  # auto, cpu, cuda, mps
    batch_size: int = 1

    # Performance optimization
    use_mixed_precision: bool = True
    optimize_for_inference: bool = True
    use_torch_compile: bool = False

    # Quantization
    quantize: bool = False
    quantization_backend: str = "fbgemm"  # fbgemm, qnnpack
    quantization_mode: str = "dynamic"  # dynamic, static, qat

    # TensorRT optimization (NVIDIA GPUs)
    use_tensorrt: bool = False
    tensorrt_precision: str = "fp16"  # fp32, fp16, int8

    # Memory management
    max_memory_usage: str = "80%"
    enable_memory_efficient_attention: bool = True

    # Output configuration
    confidence_threshold: float = 0.7
    max_concepts_output: int = 100
    max_relations_output: int = 200

    # API serving
    api_timeout: float = 30.0
    max_concurrent_requests: int = 100
    enable_request_batching: bool = True
    batch_timeout: float = 0.1


@dataclass
class ExperimentConfig:
    """Configuration for experiment tracking and monitoring."""

    # Experiment identification
    experiment_name: str = "neural_ontology_v1"
    project_name: str = "flexinexus_ml"
    run_name: Optional[str] = None
    tags: List[str] = field(default_factory=list)
    notes: Optional[str] = None

    # Weights & Biases
    use_wandb: bool = True
    wandb_entity: Optional[str] = None
    wandb_mode: str = "online"  # online, offline, disabled

    # TensorBoard
    use_tensorboard: bool = True
    tensorboard_log_dir: str = "logs/tensorboard"

    # MLflow
    use_mlflow: bool = False
    mlflow_tracking_uri: Optional[str] = None
    mlflow_experiment_name: Optional[str] = None

    # Logging configuration
    log_model: bool = True
    log_gradients: bool = False
    log_parameters: bool = True
    log_hyperparameters: bool = True
    log_every_n_steps: int = 50

    # Visualization
    save_model_graph: bool = True
    log_predictions: bool = True
    log_embeddings: bool = False
    log_attention_weights: bool = False

    # Artifacts
    save_artifacts: bool = True
    artifact_dir: str = "artifacts"
    save_checkpoints: bool = True
    save_final_model: bool = True


@dataclass
class MLConfig:
    """Complete ML configuration combining all components."""

    # Core configurations
    model: ModelConfig = field(default_factory=ModelConfig)
    training: TrainingConfig = field(default_factory=TrainingConfig)
    data: DataConfig = field(default_factory=DataConfig)
    inference: InferenceConfig = field(default_factory=InferenceConfig)
    experiment: ExperimentConfig = field(default_factory=ExperimentConfig)

    # Environment and deployment
    environment: str = "development"  # development, staging, production
    debug: bool = False
    log_level: str = "INFO"

    # Resource allocation
    max_memory_gb: Optional[float] = None
    max_cpu_cores: Optional[int] = None
    gpu_memory_fraction: float = 0.9

    # Paths and directories
    base_dir: str = "."
    model_dir: str = "models"
    data_dir: str = "data"
    output_dir: str = "outputs"
    log_dir: str = "logs"

    # Production settings
    enable_monitoring: bool = True
    enable_health_checks: bool = True
    enable_metrics: bool = True
    metrics_port: int = 8000

    def __post_init__(self):
        """Post-initialization validation and setup."""
        # Ensure directories exist
        for dir_attr in ['model_dir', 'data_dir', 'output_dir', 'log_dir']:
            dir_path = Path(getattr(self, dir_attr))
            dir_path.mkdir(parents=True, exist_ok=True)

        # Environment-specific adjustments
        if self.environment == "production":
            self.debug = False
            self.training.fast_dev_run = False
            self.training.detect_anomaly = False
        elif self.environment == "development":
            self.debug = True

    @classmethod
    def from_dict(cls, config_dict: Dict[str, Any]) -> MLConfig:
        """Create MLConfig from dictionary."""
        # Extract nested configurations
        model_config = ModelConfig(**config_dict.get('model', {}))
        training_config = TrainingConfig(**config_dict.get('training', {}))
        data_config = DataConfig(**config_dict.get('data', {}))
        inference_config = InferenceConfig(**config_dict.get('inference', {}))
        experiment_config = ExperimentConfig(**config_dict.get('experiment', {}))

        # Create main config
        main_config_dict = {k: v for k, v in config_dict.items()
                           if k not in ['model', 'training', 'data', 'inference', 'experiment']}

        return cls(
            model=model_config,
            training=training_config,
            data=data_config,
            inference=inference_config,
            experiment=experiment_config,
            **main_config_dict
        )

    def to_dict(self) -> Dict[str, Any]:
        """Convert MLConfig to dictionary."""
        from dataclasses import asdict
        return asdict(self)

    def validate(self) -> List[str]:
        """Validate configuration and return list of issues."""
        issues = []

        # Check data splits sum to 1.0
        total_split = self.data.train_split + self.data.val_split + self.data.test_split
        if abs(total_split - 1.0) > 1e-6:
            issues.append(f"Data splits sum to {total_split}, should be 1.0")

        # Check batch size compatibility
        if self.training.devices != "auto" and isinstance(self.training.devices, list):
            num_devices = len(self.training.devices)
            if self.training.batch_size % num_devices != 0:
                issues.append(
                    f"Batch size {self.training.batch_size} not divisible by "
                    f"number of devices {num_devices}"
                )

        # Check memory requirements
        if self.max_memory_gb and self.max_memory_gb < 8:
            issues.append("Recommended minimum memory is 8GB for neural ontology training")

        # Check model architecture compatibility
        if (self.model.architecture == ModelArchitecture.NEURAL_ONTOLOGY and
            self.model.num_gnn_layers < 2):
            issues.append("Neural Ontology Network requires at least 2 GNN layers")

        return issues

    def get_effective_batch_size(self) -> int:
        """Calculate effective batch size considering gradient accumulation."""
        base_batch_size = self.training.batch_size
        accumulate_steps = self.training.accumulate_grad_batches

        # Consider number of devices for distributed training
        if self.training.devices != "auto" and isinstance(self.training.devices, list):
            num_devices = len(self.training.devices)
        else:
            num_devices = 1

        return base_batch_size * accumulate_steps * num_devices


# Predefined configurations for different use cases
CONFIGS = {
    "development": MLConfig(
        environment="development",
        debug=True,
        model=ModelConfig(
            embedding_dim=256,
            hidden_dim=128,
            num_gnn_layers=2
        ),
        training=TrainingConfig(
            batch_size=16,
            max_epochs=10,
            fast_dev_run=False
        ),
        data=DataConfig(
            max_sequence_length=256,
            num_workers=2
        )
    ),

    "production": MLConfig(
        environment="production",
        debug=False,
        model=ModelConfig(
            embedding_dim=768,
            hidden_dim=512,
            num_gnn_layers=4,
            compile_model=True
        ),
        training=TrainingConfig(
            batch_size=32,
            max_epochs=100,
            precision=16,
            strategy="ddp"
        ),
        data=DataConfig(
            max_sequence_length=512,
            num_workers=8,
            cache_processed_data=True
        ),
        inference=InferenceConfig(
            quantize=True,
            use_mixed_precision=True,
            optimize_for_inference=True
        )
    ),

    "research": MLConfig(
        model=ModelConfig(
            embedding_dim=1024,
            hidden_dim=768,
            num_gnn_layers=6,
            num_transformer_layers=8
        ),
        training=TrainingConfig(
            batch_size=16,
            max_epochs=200,
            learning_rate=1e-4,
            use_ema=True,
            use_swa=True
        ),
        experiment=ExperimentConfig(
            log_gradients=True,
            log_embeddings=True,
            log_attention_weights=True
        )
    )
}


def get_config(config_name: str = "development") -> MLConfig:
    """Get predefined configuration by name."""
    if config_name not in CONFIGS:
        raise ValueError(f"Unknown config: {config_name}. Available: {list(CONFIGS.keys())}")

    return CONFIGS[config_name]


__all__ = [
    "MLConfig",
    "ModelConfig",
    "TrainingConfig",
    "DataConfig",
    "InferenceConfig",
    "ExperimentConfig",
    "ModelArchitecture",
    "OptimizerType",
    "SchedulerType",
    "DataSourceType",
    "get_config",
    "CONFIGS"
]