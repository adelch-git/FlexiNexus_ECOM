"""
Neural Ontology Training Pipeline - PyTorch Lightning Production-Grade.

THE BREAKTHROUGH: Complete training infrastructure for Neural Ontology Network
with checkpoints, metrics, early stopping, and production readiness.

Components:
- NeuralOntologyModule: PyTorch Lightning module with training/validation loops
- OntologyDataModule: Data loading and preprocessing
- Training callbacks: ModelCheckpoint, EarlyStopping, LearningRateMonitor
- Production metrics: Accuracy, F1, Loss tracking
"""

import torch
import torch.nn.functional as F
from torch.utils.data import DataLoader, Dataset
from torch_geometric.data import Data, Batch
import pytorch_lightning as pl
from pytorch_lightning.callbacks import ModelCheckpoint, EarlyStopping, LearningRateMonitor
from pytorch_lightning.loggers import TensorBoardLogger
from pathlib import Path
from typing import Dict, List, Optional, Any, Tuple
import logging
from dataclasses import dataclass

from flexinexus.core.ml.neural_ontology import (
    NeuralOntologyNetwork,
    OntologyLoss,
    create_neural_ontology_model
)
from flexinexus.core.ml.dataset_builder import Vocabulary, load_dataset

logger = logging.getLogger(__name__)


@dataclass
class TrainingConfig:
    """Training configuration."""
    # Model hyperparameters
    vocab_size: int = 10000
    embedding_dim: int = 512
    hidden_dim: int = 256
    output_dim: int = 128
    num_gnn_layers: int = 3
    dropout: float = 0.1

    # Training hyperparameters
    batch_size: int = 8  # Number of graphs per batch
    learning_rate: float = 1e-4
    weight_decay: float = 1e-5
    max_epochs: int = 100
    gradient_clip_val: float = 1.0

    # Loss weights
    concept_loss_weight: float = 1.0
    relation_loss_weight: float = 1.0
    quality_loss_weight: float = 0.5

    # Early stopping
    patience: int = 10
    min_delta: float = 0.001

    # Paths
    data_dir: Path = Path("data/neural_ontology")
    checkpoint_dir: Path = Path("checkpoints/neural_ontology")
    log_dir: Path = Path("logs/neural_ontology")

    # Hardware
    accelerator: str = "auto"  # auto, gpu, cpu
    devices: int = 1
    num_workers: int = 4


class OntologyGraphDataset(Dataset):
    """PyTorch Dataset for ontology graphs."""

    def __init__(self, graphs: List[Data]):
        self.graphs = graphs

    def __len__(self) -> int:
        return len(self.graphs)

    def __getitem__(self, idx: int) -> Data:
        return self.graphs[idx]


def collate_graphs(batch: List[Data]) -> Batch:
    """Collate function for DataLoader."""
    return Batch.from_data_list(batch)


class OntologyDataModule(pl.LightningDataModule):
    """PyTorch Lightning Data Module for Ontology Dataset."""

    def __init__(
        self,
        data_dir: Path,
        batch_size: int = 8,
        num_workers: int = 4
    ):
        super().__init__()
        self.data_dir = Path(data_dir)
        self.batch_size = batch_size
        self.num_workers = num_workers

        self.train_dataset: Optional[OntologyGraphDataset] = None
        self.val_dataset: Optional[OntologyGraphDataset] = None
        self.test_dataset: Optional[OntologyGraphDataset] = None
        self.vocabulary: Optional[Vocabulary] = None

    def setup(self, stage: Optional[str] = None):
        """Load datasets."""
        # Load vocabulary
        vocab_file = self.data_dir / "vocabulary.json"
        self.vocabulary = Vocabulary.load(vocab_file)

        # Load train/val/test splits
        if stage == "fit" or stage is None:
            train_graphs = torch.load(self.data_dir / "train_graphs.pt")
            val_graphs = torch.load(self.data_dir / "val_graphs.pt")

            self.train_dataset = OntologyGraphDataset(train_graphs)
            self.val_dataset = OntologyGraphDataset(val_graphs)

            logger.info(f"Loaded train: {len(self.train_dataset)}, val: {len(self.val_dataset)}")

        if stage == "test" or stage is None:
            test_graphs = torch.load(self.data_dir / "test_graphs.pt")
            self.test_dataset = OntologyGraphDataset(test_graphs)

            logger.info(f"Loaded test: {len(self.test_dataset)}")

    def train_dataloader(self) -> DataLoader:
        return DataLoader(
            self.train_dataset,
            batch_size=self.batch_size,
            shuffle=True,
            num_workers=self.num_workers,
            collate_fn=collate_graphs,
            pin_memory=True
        )

    def val_dataloader(self) -> DataLoader:
        return DataLoader(
            self.val_dataset,
            batch_size=self.batch_size,
            shuffle=False,
            num_workers=self.num_workers,
            collate_fn=collate_graphs,
            pin_memory=True
        )

    def test_dataloader(self) -> DataLoader:
        return DataLoader(
            self.test_dataset,
            batch_size=self.batch_size,
            shuffle=False,
            num_workers=self.num_workers,
            collate_fn=collate_graphs,
            pin_memory=True
        )


class NeuralOntologyModule(pl.LightningModule):
    """PyTorch Lightning Module for Neural Ontology Network."""

    def __init__(self, config: TrainingConfig):
        super().__init__()
        self.save_hyperparameters(config.__dict__)
        self.config = config

        # Model
        self.model = create_neural_ontology_model({
            'vocab_size': config.vocab_size,
            'embedding_dim': config.embedding_dim,
            'hidden_dim': config.hidden_dim,
            'output_dim': config.output_dim,
            'num_gnn_layers': config.num_gnn_layers,
            'dropout': config.dropout
        })

        # Loss function
        self.loss_fn = OntologyLoss(
            concept_weight=config.concept_loss_weight,
            relation_weight=config.relation_loss_weight,
            quality_weight=config.quality_loss_weight
        )

        # Metrics storage
        self.training_step_outputs = []
        self.validation_step_outputs = []

    def forward(self, batch: Batch) -> Dict[str, torch.Tensor]:
        """Forward pass."""
        return self.model(
            concept_tokens=batch.x_tokens,
            concept_types=batch.x_types,
            edge_index=batch.edge_index,
            attention_mask=batch.x_attention,
            batch=batch.batch
        )

    def training_step(self, batch: Batch, batch_idx: int) -> torch.Tensor:
        """Training step."""
        # Forward pass
        predictions = self(batch)

        # Prepare targets
        targets = {
            'concept_labels': batch.y_concept_types,
            'relation_labels': batch.y_edge_types,
            'quality_labels': batch.y_quality.unsqueeze(-1) if batch.y_quality.dim() == 1 else batch.y_quality
        }

        # Compute losses
        losses = self.loss_fn(predictions, targets)

        # Log losses
        self.log('train/loss', losses['total_loss'], on_step=True, on_epoch=True, prog_bar=True)
        self.log('train/concept_loss', losses.get('concept_loss', 0.0), on_step=False, on_epoch=True)
        self.log('train/relation_loss', losses.get('relation_loss', 0.0), on_step=False, on_epoch=True)
        self.log('train/quality_loss', losses.get('quality_loss', 0.0), on_step=False, on_epoch=True)

        # Compute accuracy
        if 'concept_labels' in targets:
            concept_acc = (predictions['concept_logits'].argmax(dim=-1) == targets['concept_labels']).float().mean()
            self.log('train/concept_acc', concept_acc, on_step=False, on_epoch=True, prog_bar=True)

        self.training_step_outputs.append(losses['total_loss'].detach())

        return losses['total_loss']

    def validation_step(self, batch: Batch, batch_idx: int) -> torch.Tensor:
        """Validation step."""
        # Forward pass
        predictions = self(batch)

        # Prepare targets
        targets = {
            'concept_labels': batch.y_concept_types,
            'relation_labels': batch.y_edge_types,
            'quality_labels': batch.y_quality.unsqueeze(-1) if batch.y_quality.dim() == 1 else batch.y_quality
        }

        # Compute losses
        losses = self.loss_fn(predictions, targets)

        # Log losses
        self.log('val/loss', losses['total_loss'], on_step=False, on_epoch=True, prog_bar=True)
        self.log('val/concept_loss', losses.get('concept_loss', 0.0), on_step=False, on_epoch=True)
        self.log('val/relation_loss', losses.get('relation_loss', 0.0), on_step=False, on_epoch=True)
        self.log('val/quality_loss', losses.get('quality_loss', 0.0), on_step=False, on_epoch=True)

        # Compute accuracy
        if 'concept_labels' in targets:
            concept_acc = (predictions['concept_logits'].argmax(dim=-1) == targets['concept_labels']).float().mean()
            self.log('val/concept_acc', concept_acc, on_step=False, on_epoch=True, prog_bar=True)

        self.validation_step_outputs.append(losses['total_loss'].detach())

        return losses['total_loss']

    def test_step(self, batch: Batch, batch_idx: int) -> Dict[str, torch.Tensor]:
        """Test step."""
        # Forward pass
        predictions = self(batch)

        # Prepare targets
        targets = {
            'concept_labels': batch.y_concept_types,
            'relation_labels': batch.y_edge_types,
            'quality_labels': batch.y_quality.unsqueeze(-1) if batch.y_quality.dim() == 1 else batch.y_quality
        }

        # Compute losses
        losses = self.loss_fn(predictions, targets)

        # Log losses
        self.log('test/loss', losses['total_loss'], on_step=False, on_epoch=True)
        self.log('test/concept_loss', losses.get('concept_loss', 0.0), on_step=False, on_epoch=True)
        self.log('test/relation_loss', losses.get('relation_loss', 0.0), on_step=False, on_epoch=True)
        self.log('test/quality_loss', losses.get('quality_loss', 0.0), on_step=False, on_epoch=True)

        # Compute accuracy
        if 'concept_labels' in targets:
            concept_acc = (predictions['concept_logits'].argmax(dim=-1) == targets['concept_labels']).float().mean()
            self.log('test/concept_acc', concept_acc, on_step=False, on_epoch=True)

        return losses

    def on_train_epoch_end(self):
        """Called at the end of training epoch."""
        if self.training_step_outputs:
            avg_loss = torch.stack(self.training_step_outputs).mean()
            self.log('train/epoch_loss', avg_loss)
            self.training_step_outputs.clear()

    def on_validation_epoch_end(self):
        """Called at the end of validation epoch."""
        if self.validation_step_outputs:
            avg_loss = torch.stack(self.validation_step_outputs).mean()
            self.log('val/epoch_loss', avg_loss)
            self.validation_step_outputs.clear()

    def configure_optimizers(self):
        """Configure optimizer and learning rate scheduler."""
        optimizer = torch.optim.AdamW(
            self.parameters(),
            lr=self.config.learning_rate,
            weight_decay=self.config.weight_decay
        )

        scheduler = torch.optim.lr_scheduler.ReduceLROnPlateau(
            optimizer,
            mode='min',
            factor=0.5,
            patience=5,
            verbose=True
        )

        return {
            'optimizer': optimizer,
            'lr_scheduler': {
                'scheduler': scheduler,
                'monitor': 'val/loss',
                'interval': 'epoch',
                'frequency': 1
            }
        }


def train_neural_ontology(config: TrainingConfig) -> Tuple[NeuralOntologyModule, pl.Trainer]:
    """Main training function."""

    # Create directories
    config.checkpoint_dir.mkdir(parents=True, exist_ok=True)
    config.log_dir.mkdir(parents=True, exist_ok=True)

    # Data module
    data_module = OntologyDataModule(
        data_dir=config.data_dir,
        batch_size=config.batch_size,
        num_workers=config.num_workers
    )

    # Model module
    model_module = NeuralOntologyModule(config)

    # Callbacks
    callbacks = [
        # Model checkpoint: save best model based on validation loss
        ModelCheckpoint(
            dirpath=config.checkpoint_dir,
            filename='neural_ontology_{epoch:02d}_{val_loss:.4f}',
            monitor='val/loss',
            mode='min',
            save_top_k=3,
            save_last=True,
            verbose=True
        ),

        # Early stopping: stop training if validation loss doesn't improve
        EarlyStopping(
            monitor='val/loss',
            patience=config.patience,
            min_delta=config.min_delta,
            mode='min',
            verbose=True
        ),

        # Learning rate monitor
        LearningRateMonitor(logging_interval='epoch')
    ]

    # Logger
    logger_tb = TensorBoardLogger(
        save_dir=config.log_dir,
        name='neural_ontology',
        version=None
    )

    # Trainer
    trainer = pl.Trainer(
        max_epochs=config.max_epochs,
        accelerator=config.accelerator,
        devices=config.devices,
        callbacks=callbacks,
        logger=logger_tb,
        gradient_clip_val=config.gradient_clip_val,
        deterministic=True,
        log_every_n_steps=1,
        val_check_interval=1.0,  # Validate every epoch
        enable_progress_bar=True,
        enable_model_summary=True
    )

    # Train
    logger.info("🚀 Starting Neural Ontology Network training")
    trainer.fit(model_module, data_module)

    # Test
    logger.info("📊 Running test evaluation")
    trainer.test(model_module, data_module)

    return model_module, trainer


def export_trained_model(
    model_module: NeuralOntologyModule,
    output_path: Path,
    vocab: Vocabulary
):
    """Export trained model for inference."""
    output_path = Path(output_path)
    output_path.mkdir(parents=True, exist_ok=True)

    # Save model weights
    model_path = output_path / "neural_ontology_weights.pt"
    torch.save(model_module.model.state_dict(), model_path)

    # Save vocabulary
    vocab_path = output_path / "vocabulary.json"
    vocab.save(vocab_path)

    # Save config
    config_path = output_path / "model_config.json"
    import json
    with open(config_path, 'w') as f:
        json.dump(model_module.config.__dict__ if hasattr(model_module.config, '__dict__') else {}, f, indent=2, default=str)

    logger.info(f"✅ Exported trained model to {output_path}")


def main():
    """Main entry point."""
    # Configuration
    config = TrainingConfig(
        vocab_size=10000,
        embedding_dim=512,
        hidden_dim=256,
        output_dim=128,
        num_gnn_layers=3,
        dropout=0.1,
        batch_size=8,
        learning_rate=1e-4,
        max_epochs=100,
        data_dir=Path("data/neural_ontology"),
        checkpoint_dir=Path("checkpoints/neural_ontology"),
        log_dir=Path("logs/neural_ontology")
    )

    # Train
    model_module, trainer = train_neural_ontology(config)

    # Export
    vocab = Vocabulary.load(config.data_dir / "vocabulary.json")
    export_trained_model(
        model_module,
        output_path=Path("models/neural_ontology"),
        vocab=vocab
    )

    print("\n🎉 Training completed!")
    print(f"   - Best model saved to: {config.checkpoint_dir}")
    print(f"   - TensorBoard logs: {config.log_dir}")
    print(f"   - Exported model: models/neural_ontology")


if __name__ == "__main__":
    logging.basicConfig(level=logging.INFO)

    # Set deterministic behavior for reproducibility
    pl.seed_everything(42, workers=True)

    main()
