"""
Production-ready Neural Ontology Trainer

Advanced training pipeline with:
- Distributed training support
- Mixed precision training
- Gradient accumulation
- Model checkpointing
- Learning rate scheduling
- Early stopping
- Experiment tracking
"""

from __future__ import annotations

import torch
import torch.nn as nn
import torch.distributed as dist
from torch.nn.parallel import DistributedDataParallel as DDP
from torch.cuda.amp import GradScaler, autocast
from torch.utils.data import DataLoader, DistributedSampler
from torch_geometric.loader import DataLoader as GeometricDataLoader

import pytorch_lightning as pl
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping, LearningRateMonitor
from pytorch_lightning.loggers import WandbLogger, TensorBoardLogger
from pytorch_lightning.strategies import DDPStrategy

import wandb
from dataclasses import dataclass, field
from typing import Dict, List, Optional, Any, Union, Tuple
import logging
import os
from pathlib import Path
import json
import time
from contextlib import contextmanager

from ..neural_ontology import NeuralOntologyNetwork, OntologyLoss
from ..observability import track_ml_inference, metrics_timer
from .data_loader import APIDataLoader, OntologyDataset
from .evaluator import ModelEvaluator, EvaluationMetrics

logger = logging.getLogger(__name__)


@dataclass
class TrainingConfig:
    """Comprehensive training configuration."""

    # Model architecture
    model_config: Dict[str, Any] = field(default_factory=dict)

    # Training hyperparameters
    batch_size: int = 32
    accumulate_grad_batches: int = 1
    max_epochs: int = 100
    learning_rate: float = 1e-4
    weight_decay: float = 1e-5
    warmup_steps: int = 1000

    # Optimization
    optimizer: str = "adamw"  # adamw, adam, sgd
    scheduler: str = "cosine"  # cosine, linear, polynomial
    gradient_clip_val: float = 1.0

    # Mixed precision
    precision: Union[int, str] = 16  # 16, 32, "bf16"

    # Distributed training
    strategy: str = "ddp"  # ddp, deepspeed, fsdp
    devices: Union[int, List[int]] = "auto"
    num_nodes: int = 1

    # Data
    num_workers: int = 4
    pin_memory: bool = True
    persistent_workers: bool = True

    # Checkpointing
    save_top_k: int = 3
    monitor_metric: str = "val_ontology_quality"
    mode: str = "max"

    # Early stopping
    patience: int = 10
    min_delta: float = 0.001

    # Experiment tracking
    experiment_name: str = "neural_ontology"
    project_name: str = "flexinexus"
    tags: List[str] = field(default_factory=list)

    # Advanced features
    compile_model: bool = False  # PyTorch 2.0 compilation
    detect_anomaly: bool = False  # Gradient anomaly detection
    profile: bool = False  # Performance profiling

    # Model serving
    export_onnx: bool = True
    export_torchscript: bool = True
    quantize_model: bool = False


class NeuralOntologyModule(pl.LightningModule):
    """PyTorch Lightning module for Neural Ontology Network."""

    def __init__(
        self,
        model: NeuralOntologyNetwork,
        config: TrainingConfig,
        class_weights: Optional[torch.Tensor] = None
    ):
        super().__init__()
        self.model = model
        self.config = config
        self.save_hyperparameters(ignore=['model'])

        # Loss function with class balancing
        self.criterion = OntologyLoss(
            concept_weight=1.0,
            relation_weight=1.0,
            quality_weight=0.5,
            contrastive_weight=0.3
        )

        # Metrics tracking
        self.train_metrics = {}
        self.val_metrics = {}

        # Performance tracking
        self.batch_times = []
        self.epoch_start_time = None

    def forward(self, batch):
        """Forward pass through the model."""
        return self.model(
            concept_tokens=batch.concept_tokens,
            concept_types=batch.concept_types,
            edge_index=batch.edge_index,
            attention_mask=batch.attention_mask,
            batch=batch.batch
        )

    def training_step(self, batch, batch_idx):
        """Training step with mixed precision and metrics tracking."""
        start_time = time.time()

        with autocast(enabled=self.config.precision == 16):
            # Forward pass
            predictions = self.forward(batch)

            # Compute losses
            losses = self.criterion(predictions, batch.targets)
            total_loss = losses['total_loss']

        # Log metrics
        for loss_name, loss_value in losses.items():
            self.log(f"train_{loss_name}", loss_value, on_step=True, on_epoch=True, prog_bar=True)

        # Track batch time
        batch_time = time.time() - start_time
        self.batch_times.append(batch_time)

        # Log additional metrics
        self.log("train_batch_time", batch_time, on_step=True)
        self.log("train_lr", self.optimizers().param_groups[0]['lr'], on_step=True)

        return total_loss

    def validation_step(self, batch, batch_idx):
        """Validation step with comprehensive evaluation."""
        with autocast(enabled=self.config.precision == 16):
            predictions = self.forward(batch)
            losses = self.criterion(predictions, batch.targets)

        # Log validation losses
        for loss_name, loss_value in losses.items():
            self.log(f"val_{loss_name}", loss_value, on_step=False, on_epoch=True, prog_bar=True)

        # Compute evaluation metrics
        metrics = self.compute_evaluation_metrics(predictions, batch.targets)
        for metric_name, metric_value in metrics.items():
            self.log(f"val_{metric_name}", metric_value, on_step=False, on_epoch=True)

        return {
            'val_loss': losses['total_loss'],
            'predictions': predictions,
            'targets': batch.targets
        }

    def test_step(self, batch, batch_idx):
        """Test step for final evaluation."""
        return self.validation_step(batch, batch_idx)

    def configure_optimizers(self):
        """Configure optimizer and learning rate scheduler."""
        # Optimizer selection
        if self.config.optimizer.lower() == "adamw":
            optimizer = torch.optim.AdamW(
                self.parameters(),
                lr=self.config.learning_rate,
                weight_decay=self.config.weight_decay,
                betas=(0.9, 0.999),
                eps=1e-8
            )
        elif self.config.optimizer.lower() == "adam":
            optimizer = torch.optim.Adam(
                self.parameters(),
                lr=self.config.learning_rate,
                weight_decay=self.config.weight_decay
            )
        else:
            raise ValueError(f"Unsupported optimizer: {self.config.optimizer}")

        # Scheduler selection
        if self.config.scheduler.lower() == "cosine":
            scheduler = torch.optim.lr_scheduler.CosineAnnealingLR(
                optimizer,
                T_max=self.config.max_epochs,
                eta_min=self.config.learning_rate * 0.01
            )
        elif self.config.scheduler.lower() == "linear":
            scheduler = torch.optim.lr_scheduler.LinearLR(
                optimizer,
                start_factor=0.1,
                total_iters=self.config.warmup_steps
            )
        else:
            scheduler = None

        if scheduler:
            return {
                "optimizer": optimizer,
                "lr_scheduler": {
                    "scheduler": scheduler,
                    "monitor": self.config.monitor_metric,
                    "interval": "epoch",
                    "frequency": 1,
                }
            }
        else:
            return optimizer

    def compute_evaluation_metrics(
        self,
        predictions: Dict[str, torch.Tensor],
        targets: Dict[str, torch.Tensor]
    ) -> Dict[str, float]:
        """Compute comprehensive evaluation metrics."""
        metrics = {}

        # Concept classification accuracy
        if 'concept_labels' in targets:
            concept_pred = torch.argmax(predictions['concept_logits'], dim=-1)
            concept_acc = (concept_pred == targets['concept_labels']).float().mean()
            metrics['concept_accuracy'] = concept_acc.item()

        # Relation prediction accuracy
        if 'relation_labels' in targets:
            relation_pred = torch.argmax(predictions['relation_logits'], dim=-1)
            relation_acc = (relation_pred == targets['relation_labels']).float().mean()
            metrics['relation_accuracy'] = relation_acc.item()

        # Ontology quality prediction
        if 'quality_labels' in targets:
            quality_mae = torch.abs(
                predictions['quality_scores'] - targets['quality_labels']
            ).mean()
            metrics['quality_mae'] = quality_mae.item()
            metrics['ontology_quality'] = predictions['quality_scores'].mean().item()

        return metrics

    def on_train_epoch_start(self):
        """Called at the start of each training epoch."""
        self.epoch_start_time = time.time()
        self.batch_times = []

    def on_train_epoch_end(self):
        """Called at the end of each training epoch."""
        if self.epoch_start_time:
            epoch_time = time.time() - self.epoch_start_time
            avg_batch_time = sum(self.batch_times) / len(self.batch_times) if self.batch_times else 0

            self.log("train_epoch_time", epoch_time)
            self.log("train_avg_batch_time", avg_batch_time)


class NeuralOntologyTrainer:
    """
    Production-ready trainer for Neural Ontology Networks.

    Handles distributed training, experiment tracking, and model serving.
    """

    def __init__(
        self,
        config: TrainingConfig,
        model: Optional[NeuralOntologyNetwork] = None,
        data_loader: Optional[APIDataLoader] = None
    ):
        self.config = config
        self.model = model
        self.data_loader = data_loader

        # Initialize PyTorch Lightning trainer
        self.trainer = self._create_trainer()

        # Performance monitoring
        self.training_start_time = None

    def _create_trainer(self) -> pl.Trainer:
        """Create PyTorch Lightning trainer with all callbacks."""
        callbacks = []

        # Model checkpointing
        checkpoint_callback = ModelCheckpoint(
            monitor=self.config.monitor_metric,
            mode=self.config.mode,
            save_top_k=self.config.save_top_k,
            save_last=True,
            filename="{epoch:02d}-{" + self.config.monitor_metric + ":.3f}",
            auto_insert_metric_name=False
        )
        callbacks.append(checkpoint_callback)

        # Early stopping
        early_stop_callback = EarlyStopping(
            monitor=self.config.monitor_metric,
            patience=self.config.patience,
            mode=self.config.mode,
            min_delta=self.config.min_delta,
            verbose=True
        )
        callbacks.append(early_stop_callback)

        # Learning rate monitoring
        lr_monitor = LearningRateMonitor(logging_interval='step')
        callbacks.append(lr_monitor)

        # Loggers
        loggers = []

        # Weights & Biases logger
        wandb_logger = WandbLogger(
            project=self.config.project_name,
            name=self.config.experiment_name,
            tags=self.config.tags
        )
        loggers.append(wandb_logger)

        # TensorBoard logger
        tb_logger = TensorBoardLogger(
            save_dir="logs",
            name=self.config.experiment_name
        )
        loggers.append(tb_logger)

        # Distributed strategy
        if self.config.strategy == "ddp":
            strategy = DDPStrategy(find_unused_parameters=False)
        else:
            strategy = self.config.strategy

        return pl.Trainer(
            max_epochs=self.config.max_epochs,
            devices=self.config.devices,
            num_nodes=self.config.num_nodes,
            strategy=strategy,
            precision=self.config.precision,
            accumulate_grad_batches=self.config.accumulate_grad_batches,
            gradient_clip_val=self.config.gradient_clip_val,
            callbacks=callbacks,
            logger=loggers,
            enable_checkpointing=True,
            enable_progress_bar=True,
            enable_model_summary=True,
            profiler="simple" if self.config.profile else None,
            detect_anomaly=self.config.detect_anomaly,
            log_every_n_steps=50,
            val_check_interval=0.5,
            check_val_every_n_epoch=1
        )

    @metrics_timer("neural_ontology_training")
    def train(
        self,
        train_dataloader: DataLoader,
        val_dataloader: Optional[DataLoader] = None,
        test_dataloader: Optional[DataLoader] = None
    ) -> Dict[str, Any]:
        """
        Train the Neural Ontology Network.

        Returns:
            Training results and metrics
        """
        self.training_start_time = time.time()

        # Create Lightning module
        model_module = NeuralOntologyModule(
            model=self.model,
            config=self.config
        )

        # Compile model for PyTorch 2.0+ if enabled
        if self.config.compile_model and hasattr(torch, 'compile'):
            model_module.model = torch.compile(model_module.model)
            logger.info("Model compiled with PyTorch 2.0")

        # Start training
        logger.info(f"Starting training with config: {self.config}")

        self.trainer.fit(
            model=model_module,
            train_dataloaders=train_dataloader,
            val_dataloaders=val_dataloader
        )

        # Test evaluation
        test_results = None
        if test_dataloader:
            test_results = self.trainer.test(model_module, test_dataloader)

        # Training summary
        training_time = time.time() - self.training_start_time
        results = {
            'training_time': training_time,
            'best_model_path': self.trainer.checkpoint_callback.best_model_path,
            'best_score': self.trainer.checkpoint_callback.best_model_score.item(),
            'test_results': test_results
        }

        # Export models for serving
        if self.config.export_onnx or self.config.export_torchscript:
            self._export_models(model_module)

        logger.info(f"Training completed in {training_time:.2f} seconds")
        return results

    def _export_models(self, model_module: NeuralOntologyModule) -> None:
        """Export trained models for production serving."""
        export_dir = Path("models/exports")
        export_dir.mkdir(parents=True, exist_ok=True)

        # Export to ONNX
        if self.config.export_onnx:
            try:
                # Create dummy input for tracing
                dummy_batch = self._create_dummy_batch()

                onnx_path = export_dir / f"{self.config.experiment_name}.onnx"
                torch.onnx.export(
                    model_module.model,
                    dummy_batch,
                    onnx_path,
                    input_names=['concept_tokens', 'concept_types', 'edge_index'],
                    output_names=['embeddings', 'concept_logits', 'relation_logits'],
                    dynamic_axes={
                        'concept_tokens': {0: 'batch_size', 1: 'sequence_length'},
                        'concept_types': {0: 'batch_size'},
                        'edge_index': {1: 'num_edges'}
                    },
                    opset_version=11
                )
                logger.info(f"Model exported to ONNX: {onnx_path}")
            except Exception as e:
                logger.error(f"ONNX export failed: {e}")

        # Export to TorchScript
        if self.config.export_torchscript:
            try:
                scripted_model = torch.jit.script(model_module.model)
                torchscript_path = export_dir / f"{self.config.experiment_name}.pt"
                scripted_model.save(torchscript_path)
                logger.info(f"Model exported to TorchScript: {torchscript_path}")
            except Exception as e:
                logger.error(f"TorchScript export failed: {e}")

    def _create_dummy_batch(self):
        """Create dummy batch for model export."""
        # This would create appropriate dummy tensors for export
        pass

    @contextmanager
    def track_experiment(self, experiment_config: Dict[str, Any]):
        """Context manager for experiment tracking."""
        run = wandb.init(
            project=self.config.project_name,
            name=self.config.experiment_name,
            config=experiment_config,
            tags=self.config.tags
        )

        try:
            yield run
        finally:
            wandb.finish()


def create_training_config(
    model_size: str = "base",
    distributed: bool = False,
    mixed_precision: bool = True
) -> TrainingConfig:
    """Factory function for creating training configurations."""

    base_config = {
        "small": {
            "batch_size": 64,
            "learning_rate": 2e-4,
            "max_epochs": 50
        },
        "base": {
            "batch_size": 32,
            "learning_rate": 1e-4,
            "max_epochs": 100
        },
        "large": {
            "batch_size": 16,
            "learning_rate": 5e-5,
            "max_epochs": 200
        }
    }

    config = TrainingConfig(**base_config[model_size])

    if distributed:
        config.strategy = "ddp"
        config.devices = -1  # Use all available GPUs

    if mixed_precision:
        config.precision = 16

    return config


__all__ = [
    "NeuralOntologyTrainer",
    "NeuralOntologyModule",
    "TrainingConfig",
    "create_training_config"
]