"""
Neural Ontology Network (NON) - Script d'entraînement.

Entraîne le GNN (Graph Neural Network) sur des mappings validés pour améliorer
les prédictions de mapping automatique.

Usage:
    python train_neural_ontology.py --data data/training/ --epochs 50
    python train_neural_ontology.py --evaluate  # Évaluation seule
"""

import argparse
import json
import logging
from pathlib import Path
from typing import List, Dict, Any
import torch
from datetime import datetime

# Lazy imports (éviter circular dependencies)
try:
    from flexinexus.core.ontology.neural import NeuralOntologyNetwork, GNNTrainer
    from flexinexus.core.metrics import update_non_metrics
except ImportError:
    print("⚠️  Modules ML non disponibles. Installez: pip install -r requirements-ml.txt")
    exit(1)

logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger(__name__)


def load_training_data(data_dir: Path) -> List[Dict[str, Any]]:
    """Charge les données d'entraînement depuis les fichiers JSONL."""
    training_samples = []

    for jsonl_file in data_dir.glob("**/*.jsonl"):
        logger.info(f"Loading training data from {jsonl_file}")
        with open(jsonl_file, 'r', encoding='utf-8') as f:
            for line in f:
                if line.strip():
                    sample = json.loads(line)
                    training_samples.append(sample)

    logger.info(f"Loaded {len(training_samples)} training samples")
    return training_samples


def prepare_datasets(
    samples: List[Dict[str, Any]],
    train_ratio: float = 0.8
) -> tuple:
    """Divise les données en train/validation."""
    import random
    random.shuffle(samples)

    split_idx = int(len(samples) * train_ratio)
    train_data = samples[:split_idx]
    val_data = samples[split_idx:]

    logger.info(f"Training samples: {len(train_data)}")
    logger.info(f"Validation samples: {len(val_data)}")

    return train_data, val_data


def train_non(
    train_data: List[Dict[str, Any]],
    val_data: List[Dict[str, Any]],
    epochs: int = 50,
    batch_size: int = 32,
    learning_rate: float = 0.001
) -> Dict[str, float]:
    """
    Entraîne le Neural Ontology Network.

    Args:
        train_data: Données d'entraînement
        val_data: Données de validation
        epochs: Nombre d'époques
        batch_size: Taille des batches
        learning_rate: Taux d'apprentissage

    Returns:
        Métriques finales
    """
    logger.info("🧠 Initializing Neural Ontology Network...")

    # Initialiser le modèle
    non = NeuralOntologyNetwork(
        hidden_dim=256,
        num_layers=3,
        dropout=0.1
    )

    # Initialiser le trainer
    trainer = GNNTrainer(
        model=non,
        learning_rate=learning_rate,
        device='cuda' if torch.cuda.is_available() else 'cpu'
    )

    logger.info(f"Device: {trainer.device}")
    logger.info(f"Model parameters: {sum(p.numel() for p in non.parameters()):,}")

    # Entraînement
    logger.info(f"🚀 Starting training: {epochs} epochs, batch size {batch_size}")

    best_val_hit1 = 0.0
    results = {}

    for epoch in range(1, epochs + 1):
        # Train
        train_loss = trainer.train_epoch(train_data, batch_size)

        # Validation
        val_metrics = trainer.evaluate(val_data)

        logger.info(
            f"Epoch {epoch}/{epochs} | "
            f"Train Loss: {train_loss:.4f} | "
            f"Val Hit@1: {val_metrics['hit@1']:.2%} | "
            f"Val Hit@5: {val_metrics['hit@5']:.2%} | "
            f"Val MRR: {val_metrics['mrr']:.4f}"
        )

        # Sauvegarder le meilleur modèle
        if val_metrics['hit@1'] > best_val_hit1:
            best_val_hit1 = val_metrics['hit@1']
            trainer.save_checkpoint(f"models/non_best_epoch_{epoch}.pt")
            logger.info(f"  ✅ New best model saved (Hit@1: {best_val_hit1:.2%})")

        # Mettre à jour métriques Prometheus
        try:
            update_non_metrics(
                hit_at_1=val_metrics['hit@1'],
                hit_at_5=val_metrics['hit@5'],
                avg_confidence=val_metrics.get('avg_confidence', 0.0),
                training_samples=len(train_data)
            )
        except Exception as e:
            logger.warning(f"Could not update Prometheus metrics: {e}")

    # Résultats finaux
    final_metrics = trainer.evaluate(val_data)
    results = {
        'final_hit@1': final_metrics['hit@1'],
        'final_hit@5': final_metrics['hit@5'],
        'final_mrr': final_metrics['mrr'],
        'best_hit@1': best_val_hit1,
        'epochs': epochs,
        'training_samples': len(train_data),
        'validation_samples': len(val_data),
        'timestamp': datetime.utcnow().isoformat()
    }

    # Sauvegarder le modèle final
    trainer.save_checkpoint("models/non_final.pt")
    logger.info(f"✅ Final model saved: models/non_final.pt")

    # Sauvegarder les résultats
    results_file = Path("models") / f"training_results_{datetime.now().strftime('%Y%m%d_%H%M%S')}.json"
    results_file.parent.mkdir(parents=True, exist_ok=True)
    with open(results_file, 'w') as f:
        json.dump(results, f, indent=2)
    logger.info(f"📊 Results saved: {results_file}")

    return results


def evaluate_only(data_dir: Path) -> Dict[str, float]:
    """Évalue un modèle existant sur les données de validation."""
    logger.info("📊 Evaluation mode")

    # Charger données
    samples = load_training_data(data_dir)
    _, val_data = prepare_datasets(samples)

    # Charger modèle
    model_path = Path("models/non_final.pt")
    if not model_path.exists():
        logger.error(f"Model not found: {model_path}")
        return {}

    logger.info(f"Loading model from {model_path}")
    non = NeuralOntologyNetwork.load(model_path)
    trainer = GNNTrainer(non)

    # Évaluer
    metrics = trainer.evaluate(val_data)

    logger.info("📊 Evaluation Results:")
    logger.info(f"  Hit@1: {metrics['hit@1']:.2%}")
    logger.info(f"  Hit@5: {metrics['hit@5']:.2%}")
    logger.info(f"  MRR: {metrics['mrr']:.4f}")

    return metrics


def main():
    parser = argparse.ArgumentParser(description="Train Neural Ontology Network")
    parser.add_argument(
        "--data",
        type=str,
        default="data/neural_ontology/training",
        help="Training data directory"
    )
    parser.add_argument(
        "--epochs",
        type=int,
        default=50,
        help="Number of training epochs"
    )
    parser.add_argument(
        "--batch-size",
        type=int,
        default=32,
        help="Batch size"
    )
    parser.add_argument(
        "--lr",
        type=float,
        default=0.001,
        help="Learning rate"
    )
    parser.add_argument(
        "--evaluate",
        action="store_true",
        help="Evaluate existing model only"
    )

    args = parser.parse_args()

    data_dir = Path(args.data)
    if not data_dir.exists():
        logger.error(f"Data directory not found: {data_dir}")
        logger.info("Please create training data files (*.jsonl) in:")
        logger.info(f"  {data_dir}/")
        return

    if args.evaluate:
        # Evaluation seule
        evaluate_only(data_dir)
    else:
        # Entraînement
        samples = load_training_data(data_dir)
        if len(samples) < 10:
            logger.error("Not enough training samples. Need at least 10.")
            return

        train_data, val_data = prepare_datasets(samples)

        results = train_non(
            train_data,
            val_data,
            epochs=args.epochs,
            batch_size=args.batch_size,
            learning_rate=args.lr
        )

        logger.info("\n" + "=" * 60)
        logger.info("  TRAINING COMPLETE")
        logger.info("=" * 60)
        logger.info(f"  Best Hit@1: {results['best_hit@1']:.2%}")
        logger.info(f"  Final Hit@1: {results['final_hit@1']:.2%}")
        logger.info(f"  Final Hit@5: {results['final_hit@5']:.2%}")
        logger.info(f"  MRR: {results['final_mrr']:.4f}")
        logger.info("=" * 60)


if __name__ == "__main__":
    main()
