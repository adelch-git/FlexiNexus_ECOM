"""
Domain Classifier - Production-ready BERT-based classifier.

Features:
- Fine-tuned BERT for domain classification
- ONNX inference for fast predictions (<10ms)
- Multi-domain support (6 domains)
- Confidence scoring
- Model versioning
"""

from __future__ import annotations

import logging
import time
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, List, Optional, Tuple

import numpy as np
from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# Pydantic Models

class DomainPrediction(BaseModel):
    """Domain prediction result."""
    
    domain: str = Field(..., description="Predicted domain")
    confidence: float = Field(..., ge=0.0, le=1.0, description="Prediction confidence")
    all_probabilities: Dict[str, float] = Field(..., description="All domain probabilities")
    latency_ms: float = Field(..., ge=0, description="Inference latency")


# Domain Classifier (ONNX Inference)

@dataclass
class DomainClassifierONNX:
    """
    Production ONNX-based domain classifier.
    
    Features:
    - Fast inference (<10ms target)
    - ONNX Runtime optimization
    - Batch prediction support
    - Confidence scoring
    
    Usage:
        classifier = DomainClassifierONNX(model_path="models/domain_classifier.onnx")
        result = classifier.predict("Find a birthday gift")
    """
    
    model_path: Path
    tokenizer_path: Optional[Path] = None
    
    # Model components (loaded lazily)
    _onnx_session: Optional[Any] = field(default=None, init=False)
    _tokenizer: Optional[Any] = field(default=None, init=False)
    
    # Domain mapping
    _domain_labels: List[str] = field(default_factory=lambda: [
        "ecommerce",
        "procurement",
        "lead_generation",
        "travel",
        "real_estate",
        "jobs"
    ], init=False)
    
    # Statistics
    _total_predictions: int = field(default=0, init=False)
    _total_latency_ms: float = field(default=0.0, init=False)
    
    def __post_init__(self):
        """Lazy initialization - models loaded on first predict."""
        logger.info(f"DomainClassifierONNX initialized (model: {self.model_path})")
    
    def _load_model(self):
        """Load ONNX model and tokenizer."""
        if self._onnx_session is not None:
            return
        
        try:
            import onnxruntime as ort
            from transformers import AutoTokenizer
            
            # Load ONNX session
            logger.info(f"Loading ONNX model from {self.model_path}")
            
            sess_options = ort.SessionOptions()
            sess_options.graph_optimization_level = ort.GraphOptimizationLevel.ORT_ENABLE_ALL
            sess_options.intra_op_num_threads = 4
            
            self._onnx_session = ort.InferenceSession(
                str(self.model_path),
                sess_options=sess_options,
                providers=['CPUExecutionProvider']  # GPU: 'CUDAExecutionProvider'
            )
            
            # Load tokenizer
            tokenizer_path = self.tokenizer_path or self.model_path.parent / "tokenizer"
            logger.info(f"Loading tokenizer from {tokenizer_path}")
            
            self._tokenizer = AutoTokenizer.from_pretrained(str(tokenizer_path))
            
            logger.info(
                f"✅ Domain classifier loaded "
                f"(labels: {len(self._domain_labels)}, "
                f"providers: {self._onnx_session.get_providers()})"
            )
            
        except ImportError as e:
            logger.error(
                f"❌ Failed to load domain classifier: {e}. "
                "Install: pip install onnxruntime transformers"
            )
            raise
        except Exception as e:
            logger.error(f"❌ Failed to load domain classifier: {e}")
            raise
    
    def predict(self, text: str) -> DomainPrediction:
        """
        Predict domain for query text.
        
        Args:
            text: Query text
            
        Returns:
            Domain prediction with confidence
        """
        start_time = time.perf_counter()
        
        # Load model if needed
        self._load_model()
        
        try:
            # Tokenize
            inputs = self._tokenizer(
                text,
                return_tensors="np",
                padding=True,
                truncation=True,
                max_length=128
            )
            
            # ONNX inference
            onnx_inputs = {
                "input_ids": inputs["input_ids"].astype(np.int64),
                "attention_mask": inputs["attention_mask"].astype(np.int64),
            }
            
            outputs = self._onnx_session.run(None, onnx_inputs)
            logits = outputs[0][0]  # First output, first batch item
            
            # Softmax
            probabilities = self._softmax(logits)
            
            # Get prediction
            predicted_idx = int(np.argmax(probabilities))
            predicted_domain = self._domain_labels[predicted_idx]
            confidence = float(probabilities[predicted_idx])
            
            # All probabilities
            all_probs = {
                domain: float(prob)
                for domain, prob in zip(self._domain_labels, probabilities)
            }
            
            latency_ms = (time.perf_counter() - start_time) * 1000
            
            # Update statistics
            self._total_predictions += 1
            self._total_latency_ms += latency_ms
            
            logger.debug(
                f"Domain predicted: {predicted_domain} "
                f"(confidence: {confidence:.3f}, latency: {latency_ms:.2f}ms)"
            )
            
            return DomainPrediction(
                domain=predicted_domain,
                confidence=confidence,
                all_probabilities=all_probs,
                latency_ms=latency_ms
            )
            
        except Exception as e:
            logger.error(f"Prediction failed: {e}")
            raise
    
    def predict_batch(self, texts: List[str]) -> List[DomainPrediction]:
        """
        Predict domains for multiple texts (batch inference).
        
        Args:
            texts: List of query texts
            
        Returns:
            List of domain predictions
        """
        # Load model if needed
        self._load_model()
        
        try:
            # Tokenize batch
            inputs = self._tokenizer(
                texts,
                return_tensors="np",
                padding=True,
                truncation=True,
                max_length=128
            )
            
            # ONNX inference
            onnx_inputs = {
                "input_ids": inputs["input_ids"].astype(np.int64),
                "attention_mask": inputs["attention_mask"].astype(np.int64),
            }
            
            outputs = self._onnx_session.run(None, onnx_inputs)
            logits_batch = outputs[0]
            
            # Process each prediction
            results = []
            for i, logits in enumerate(logits_batch):
                start_time = time.perf_counter()
                
                probabilities = self._softmax(logits)
                predicted_idx = int(np.argmax(probabilities))
                predicted_domain = self._domain_labels[predicted_idx]
                confidence = float(probabilities[predicted_idx])
                
                all_probs = {
                    domain: float(prob)
                    for domain, prob in zip(self._domain_labels, probabilities)
                }
                
                latency_ms = (time.perf_counter() - start_time) * 1000
                
                results.append(DomainPrediction(
                    domain=predicted_domain,
                    confidence=confidence,
                    all_probabilities=all_probs,
                    latency_ms=latency_ms
                ))
            
            # Update statistics
            self._total_predictions += len(results)
            
            return results
            
        except Exception as e:
            logger.error(f"Batch prediction failed: {e}")
            raise
    
    @staticmethod
    def _softmax(x: np.ndarray) -> np.ndarray:
        """Compute softmax probabilities."""
        exp_x = np.exp(x - np.max(x))  # Numerical stability
        return exp_x / exp_x.sum()
    
    def get_stats(self) -> Dict[str, any]:
        """Get classifier statistics."""
        avg_latency = (
            self._total_latency_ms / self._total_predictions
            if self._total_predictions > 0
            else 0.0
        )
        
        return {
            "total_predictions": self._total_predictions,
            "average_latency_ms": avg_latency,
            "model_loaded": self._onnx_session is not None,
            "domains": self._domain_labels,
        }


# Domain Classifier Model (Training)

@dataclass
class DomainClassifierModel:
    """
    Domain classifier training pipeline.
    
    Features:
    - BERT fine-tuning (bert-base-multilingual-cased)
    - Training data generation
    - Evaluation metrics
    - ONNX export
    
    Production-ready training pipeline for domain classification.
    """
    
    model_name: str = "bert-base-multilingual-cased"
    num_domains: int = 6
    max_length: int = 128
    
    # Model components
    _model: Optional[Any] = field(default=None, init=False)
    _tokenizer: Optional[Any] = field(default=None, init=False)
    
    # Domain mapping
    _domain_labels: List[str] = field(default_factory=lambda: [
        "ecommerce",
        "procurement",
        "lead_generation",
        "travel",
        "real_estate",
        "jobs"
    ], init=False)
    
    def __post_init__(self):
        """Initialize model and tokenizer."""
        logger.info(f"Initializing domain classifier training (model: {self.model_name})")
    
    def load_model(self):
        """Load pre-trained BERT model."""
        try:
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            
            logger.info(f"Loading model: {self.model_name}")
            
            self._tokenizer = AutoTokenizer.from_pretrained(self.model_name)
            self._model = AutoModelForSequenceClassification.from_pretrained(
                self.model_name,
                num_labels=self.num_domains
            )
            
            logger.info("✅ Model loaded successfully")
            
        except ImportError as e:
            logger.error(f"❌ Failed to load model: {e}. Install: pip install transformers torch")
            raise
    
    def train(
        self,
        train_texts: List[str],
        train_labels: List[int],
        val_texts: Optional[List[str]] = None,
        val_labels: Optional[List[int]] = None,
        num_epochs: int = 3,
        batch_size: int = 16,
        learning_rate: float = 2e-5,
        output_dir: str = "models/domain_classifier",
    ) -> Dict[str, float]:
        """
        Train domain classifier.
        
        Args:
            train_texts: Training texts
            train_labels: Training labels (0-5 for 6 domains)
            val_texts: Validation texts
            val_labels: Validation labels
            num_epochs: Number of training epochs
            batch_size: Batch size
            learning_rate: Learning rate
            output_dir: Output directory for model
            
        Returns:
            Training metrics
        """
        try:
            from transformers import Trainer, TrainingArguments
            from torch.utils.data import Dataset
            import torch
            
            # Load model if needed
            if self._model is None:
                self.load_model()
            
            # Create dataset
            class DomainDataset(Dataset):
                def __init__(self, texts, labels, tokenizer, max_length):
                    self.encodings = tokenizer(
                        texts,
                        truncation=True,
                        padding=True,
                        max_length=max_length,
                        return_tensors="pt"
                    )
                    self.labels = torch.tensor(labels)
                
                def __getitem__(self, idx):
                    item = {key: val[idx] for key, val in self.encodings.items()}
                    item["labels"] = self.labels[idx]
                    return item
                
                def __len__(self):
                    return len(self.labels)
            
            train_dataset = DomainDataset(
                train_texts, train_labels, self._tokenizer, self.max_length
            )
            
            val_dataset = None
            if val_texts and val_labels:
                val_dataset = DomainDataset(
                    val_texts, val_labels, self._tokenizer, self.max_length
                )
            
            # Training arguments
            training_args = TrainingArguments(
                output_dir=output_dir,
                num_train_epochs=num_epochs,
                per_device_train_batch_size=batch_size,
                per_device_eval_batch_size=batch_size,
                learning_rate=learning_rate,
                weight_decay=0.01,
                logging_dir=f"{output_dir}/logs",
                logging_steps=100,
                evaluation_strategy="epoch" if val_dataset else "no",
                save_strategy="epoch",
                load_best_model_at_end=True if val_dataset else False,
                metric_for_best_model="accuracy" if val_dataset else None,
            )
            
            # Metrics
            def compute_metrics(eval_pred):
                predictions, labels = eval_pred
                predictions = predictions.argmax(axis=1)
                accuracy = (predictions == labels).mean()
                return {"accuracy": accuracy}
            
            # Trainer
            trainer = Trainer(
                model=self._model,
                args=training_args,
                train_dataset=train_dataset,
                eval_dataset=val_dataset,
                compute_metrics=compute_metrics if val_dataset else None,
            )
            
            # Train
            logger.info("🚀 Starting training...")
            train_result = trainer.train()
            
            # Evaluate
            metrics = {}
            if val_dataset:
                logger.info("📊 Evaluating...")
                eval_result = trainer.evaluate()
                metrics = eval_result
            
            # Save model
            logger.info(f"💾 Saving model to {output_dir}")
            trainer.save_model(output_dir)
            self._tokenizer.save_pretrained(f"{output_dir}/tokenizer")
            
            logger.info("✅ Training complete!")
            
            return metrics
            
        except ImportError as e:
            logger.error(f"❌ Training failed: {e}. Install: pip install transformers torch")
            raise
        except Exception as e:
            logger.error(f"❌ Training failed: {e}")
            raise
    
    def export_to_onnx(
        self,
        model_dir: str,
        output_path: str,
        opset_version: int = 14,
    ):
        """
        Export trained model to ONNX format.
        
        Args:
            model_dir: Directory with trained model
            output_path: Output ONNX file path
            opset_version: ONNX opset version
        """
        try:
            import torch
            from transformers import AutoModelForSequenceClassification, AutoTokenizer
            
            logger.info(f"Loading model from {model_dir}")
            model = AutoModelForSequenceClassification.from_pretrained(model_dir)
            tokenizer = AutoTokenizer.from_pretrained(f"{model_dir}/tokenizer")
            
            # Dummy input
            dummy_input = tokenizer(
                "sample query",
                return_tensors="pt",
                padding=True,
                truncation=True,
                max_length=self.max_length
            )
            
            # Export to ONNX
            logger.info(f"Exporting to ONNX: {output_path}")
            
            torch.onnx.export(
                model,
                (dummy_input["input_ids"], dummy_input["attention_mask"]),
                output_path,
                input_names=["input_ids", "attention_mask"],
                output_names=["logits"],
                dynamic_axes={
                    "input_ids": {0: "batch", 1: "sequence"},
                    "attention_mask": {0: "batch", 1: "sequence"},
                    "logits": {0: "batch"}
                },
                opset_version=opset_version,
            )
            
            # Copy tokenizer
            import shutil
            tokenizer_out = Path(output_path).parent / "tokenizer"
            if tokenizer_out.exists():
                shutil.rmtree(tokenizer_out)
            shutil.copytree(f"{model_dir}/tokenizer", tokenizer_out)
            
            logger.info("✅ ONNX export complete!")
            logger.info(f"   Model: {output_path}")
            logger.info(f"   Tokenizer: {tokenizer_out}")
            
        except ImportError as e:
            logger.error(f"❌ ONNX export failed: {e}. Install: pip install torch transformers")
            raise
        except Exception as e:
            logger.error(f"❌ ONNX export failed: {e}")
            raise
    
    def generate_training_data(
        self,
        samples_per_domain: int = 200
    ) -> Tuple[List[str], List[int]]:
        """
        Generate synthetic training data for domain classification.
        
        Args:
            samples_per_domain: Number of samples per domain
            
        Returns:
            (texts, labels) tuple
        """
        logger.info(f"Generating training data ({samples_per_domain} samples per domain)")
        
        # Domain-specific query templates
        templates = {
            "ecommerce": [
                "Find {product} for under {price}",
                "Best {product} for {occasion}",
                "Buy {product} online",
                "Looking for {product} recommendations",
                "{product} deals and discounts",
                "Compare {product} prices",
                "Gift ideas: {product}",
                "Shop for {product}",
            ],
            "procurement": [
                "Public tender for {service}",
                "Government contract: {service}",
                "RFP for {service}",
                "Procurement opportunity: {service}",
                "Bid on {service} project",
                "Public sector {service} tender",
                "Call for proposals: {service}",
                "Government RFQ: {service}",
            ],
            "lead_generation": [
                "Companies hiring for {role}",
                "B2B leads for {industry}",
                "Sales prospects in {industry}",
                "Contact list for {industry}",
                "Business leads: {industry}",
                "Find decision makers in {industry}",
                "Email list for {industry}",
                "Target audience: {industry}",
            ],
            "travel": [
                "Book flights to {destination}",
                "Hotels in {destination}",
                "Travel deals to {destination}",
                "{destination} vacation packages",
                "Cheap flights to {destination}",
                "Accommodation in {destination}",
                "Things to do in {destination}",
                "{destination} travel guide",
            ],
            "real_estate": [
                "Houses for sale in {location}",
                "Rent apartment in {location}",
                "Real estate in {location}",
                "Buy property in {location}",
                "{location} property listings",
                "Homes for sale: {location}",
                "Commercial real estate in {location}",
                "Land for sale in {location}",
            ],
            "jobs": [
                "Jobs in {industry}",
                "Hiring: {role}",
                "Career opportunities in {industry}",
                "Find {role} positions",
                "{industry} job openings",
                "Apply for {role}",
                "Remote {role} jobs",
                "{industry} recruitment",
            ],
        }
        
        # Fill-in values
        values = {
            "product": ["smartphone", "laptop", "headphones", "watch", "camera", "tablet"],
            "price": ["$100", "€50", "$500", "€200"],
            "occasion": ["birthday", "christmas", "anniversary"],
            "service": ["IT services", "construction", "consulting", "maintenance"],
            "role": ["engineer", "developer", "manager", "analyst"],
            "industry": ["tech", "finance", "healthcare", "manufacturing"],
            "destination": ["Paris", "Tokyo", "New York", "London"],
            "location": ["downtown", "suburbs", "city center"],
        }
        
        texts = []
        labels = []
        
        import random
        random.seed(42)
        
        for domain_idx, (domain, query_templates) in enumerate(templates.items()):
            for _ in range(samples_per_domain):
                # Pick random template
                template = random.choice(query_templates)
                
                # Fill placeholders
                query = template
                for key, vals in values.items():
                    if f"{{{key}}}" in query:
                        query = query.replace(f"{{{key}}}", random.choice(vals))
                
                texts.append(query)
                labels.append(domain_idx)
        
        logger.info(f"✅ Generated {len(texts)} training samples")
        
        return texts, labels


# Singleton instance

_domain_classifier_onnx: Optional[DomainClassifierONNX] = None


def get_domain_classifier(model_path: Optional[Path] = None) -> Optional[DomainClassifierONNX]:
    """
    Get singleton domain classifier instance.
    
    Args:
        model_path: Path to ONNX model (optional, uses default if not provided)
        
    Returns:
        Domain classifier instance or None if model not available
    """
    global _domain_classifier_onnx
    
    if _domain_classifier_onnx is None:
        if model_path is None:
            # Try default path
            default_path = Path("models/domain_classifier/model.onnx")
            if not default_path.exists():
                logger.warning(
                    f"Domain classifier model not found at {default_path}. "
                    "Run training script to create model."
                )
                return None
            model_path = default_path
        
        _domain_classifier_onnx = DomainClassifierONNX(model_path=model_path)
    
    return _domain_classifier_onnx

