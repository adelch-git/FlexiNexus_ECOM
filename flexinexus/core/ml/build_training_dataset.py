"""
Build Training Dataset for Neural Ontology Network

Extrait des exemples d'entraînement depuis les ontologies existantes (eBay, Shopify, Stripe, GitHub)
pour entraîner le GNN.
"""

import yaml
import json
import torch
from pathlib import Path
from typing import List, Dict, Tuple, Any
from dataclasses import dataclass, asdict
from collections import defaultdict
import logging

logger = logging.getLogger(__name__)


@dataclass
class TrainingExample:
    """Un exemple d'entraînement pour le GNN."""
    api_name: str
    domain: str
    concepts: List[Tuple[str, str]]  # (name, type)
    relations: List[Tuple[str, str, str]]  # (source, target, relation_type)
    metadata: Dict[str, Any]


class NeuralOntologyDatasetBuilder:
    """
    Construit un dataset d'entraînement depuis les ontologies YAML existantes.

    Processus:
    1. Scan ontology/ pour trouver tous les packs
    2. Parser concepts.yml, mapping.yml, synonyms.yml
    3. Créer des exemples d'entraînement (concepts + relations)
    4. Sauvegarder en format PyTorch
    """

    def __init__(self, ontology_dir: Path):
        self.ontology_dir = Path(ontology_dir)
        self.examples: List[TrainingExample] = []

    def build_dataset(self) -> List[TrainingExample]:
        """Construit le dataset complet."""
        logger.info(f"🔍 Scanning ontologies in {self.ontology_dir}")

        # Scan chaque plateforme
        platforms = self._discover_platforms()

        for platform in platforms:
            try:
                examples = self._extract_examples_from_platform(platform)
                self.examples.extend(examples)
                logger.info(f"  ✅ {platform}: {len(examples)} examples extracted")
            except Exception as e:
                logger.warning(f"  ⚠️ {platform}: Failed to extract ({e})")

        logger.info(f"\n📊 Total: {len(self.examples)} training examples")
        return self.examples

    def _discover_platforms(self) -> List[str]:
        """Découvre toutes les plateformes disponibles."""
        platforms = []
        for path in self.ontology_dir.iterdir():
            if path.is_dir() and not path.name.startswith('.'):
                # Vérifier si contient au moins concepts.yml ou mapping.yml
                if (path / 'concepts.yml').exists() or (path / 'mapping.yml').exists():
                    platforms.append(path.name)
        return platforms

    def _extract_examples_from_platform(self, platform: str) -> List[TrainingExample]:
        """Extrait des exemples d'entraînement pour une plateforme."""
        platform_dir = self.ontology_dir / platform
        examples = []

        # Charger concepts
        concepts_file = platform_dir / 'concepts.yml'
        mapping_file = platform_dir / 'mapping.yml'
        synonyms_file = platform_dir / 'synonyms.yml'

        concepts_data = None
        if concepts_file.exists():
            with open(concepts_file, 'r', encoding='utf-8') as f:
                concepts_data = yaml.safe_load(f)

        if not concepts_data or 'concepts' not in concepts_data:
            return []

        # Extraire domaine
        domain = concepts_data.get('domain', 'unknown')
        if not domain or domain == 'unknown':
            # Inférer depuis platform
            domain_map = {
                'ebay': 'ecommerce',
                'shopify': 'ecommerce',
                'amazon': 'ecommerce',
                'stripe': 'finance',
                'github': 'developer',
                'petstore': 'ecommerce',
                'jsonapi': 'generic'
            }
            domain = domain_map.get(platform, 'unknown')

        # Extraire concepts
        concepts = []
        relations = []

        for concept_name, concept_def in concepts_data['concepts'].items():
            # Type de concept (par défaut entity)
            concept_type = concept_def.get('type', 'entity')

            concepts.append((concept_name, concept_type))

            # Extraire relations implicites depuis include_keywords
            if 'include_keywords' in concept_def:
                for keyword in concept_def['include_keywords']:
                    if keyword != concept_name.lower():
                        # Relation synonyme
                        concepts.append((keyword, 'field'))
                        relations.append((concept_name, keyword, 'similar_to'))

        # Charger mapping pour extraire relations supplémentaires
        if mapping_file.exists():
            with open(mapping_file, 'r', encoding='utf-8') as f:
                mapping_data = yaml.safe_load(f)

            if mapping_data and 'mappings' in mapping_data:
                for mapping in mapping_data.get('mappings', []):
                    source = mapping.get('source_field', '')
                    target = mapping.get('target_concept', '')

                    if source and target:
                        # Extraire nom de champ
                        field_name = source.split('.')[-1] if '.' in source else source

                        # Ajouter concept si pas déjà présent
                        if field_name not in [c[0] for c in concepts]:
                            concepts.append((field_name, 'field'))

                        # Relation: field -> concept
                        relations.append((field_name, target, 'maps_to'))

        # Créer exemple d'entraînement
        if concepts:
            example = TrainingExample(
                api_name=platform,
                domain=domain,
                concepts=concepts,
                relations=relations,
                metadata={
                    'version': concepts_data.get('version', '1.0'),
                    'num_concepts': len(concepts),
                    'num_relations': len(relations)
                }
            )
            examples.append(example)

        return examples

    def save_dataset(self, output_path: Path):
        """Sauvegarde le dataset en JSON."""
        data = {
            'metadata': {
                'total_examples': len(self.examples),
                'platforms': list(set(ex.api_name for ex in self.examples)),
                'domains': list(set(ex.domain for ex in self.examples))
            },
            'examples': [asdict(ex) for ex in self.examples]
        }

        with open(output_path, 'w', encoding='utf-8') as f:
            json.dump(data, f, indent=2)

        logger.info(f"💾 Dataset saved to {output_path}")

    def save_pytorch_dataset(self, output_dir: Path):
        """Sauvegarde en format PyTorch pour entraînement."""
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Sauvegarder exemples bruts
        examples_file = output_dir / 'training_examples.json'
        self.save_dataset(examples_file)

        # Créer splits train/val/test (70/15/15)
        import random
        random.shuffle(self.examples)

        n = len(self.examples)
        train_end = int(0.7 * n)
        val_end = int(0.85 * n)

        splits = {
            'train': self.examples[:train_end],
            'val': self.examples[train_end:val_end],
            'test': self.examples[val_end:]
        }

        for split_name, split_examples in splits.items():
            split_file = output_dir / f'{split_name}_examples.json'
            data = {
                'metadata': {
                    'split': split_name,
                    'num_examples': len(split_examples)
                },
                'examples': [asdict(ex) for ex in split_examples]
            }

            with open(split_file, 'w', encoding='utf-8') as f:
                json.dump(data, f, indent=2)

            logger.info(f"  📁 {split_name}: {len(split_examples)} examples → {split_file.name}")

        logger.info(f"\n✅ PyTorch dataset ready in {output_dir}")

    def get_statistics(self) -> Dict[str, Any]:
        """Retourne statistiques du dataset."""
        stats = {
            'total_examples': len(self.examples),
            'platforms': defaultdict(int),
            'domains': defaultdict(int),
            'avg_concepts_per_example': 0,
            'avg_relations_per_example': 0
        }

        total_concepts = 0
        total_relations = 0

        for ex in self.examples:
            stats['platforms'][ex.api_name] += 1
            stats['domains'][ex.domain] += 1
            total_concepts += len(ex.concepts)
            total_relations += len(ex.relations)

        if self.examples:
            stats['avg_concepts_per_example'] = total_concepts / len(self.examples)
            stats['avg_relations_per_example'] = total_relations / len(self.examples)

        # Convertir defaultdict en dict normal
        stats['platforms'] = dict(stats['platforms'])
        stats['domains'] = dict(stats['domains'])

        return stats


def main():
    """Build the dataset."""
    import sys
    from pathlib import Path

    # Chemins
    project_root = Path(__file__).parent.parent.parent.parent.parent
    ontology_dir = project_root / 'ontology'
    output_dir = project_root / 'curateur-cadeaux' / 'backend' / 'data' / 'neural_ontology'

    # Vérifier que ontology dir existe
    if not ontology_dir.exists():
        print(f"❌ Ontology directory not found: {ontology_dir}")
        sys.exit(1)

    print("🚀 Building Neural Ontology Training Dataset\n")

    # Builder
    builder = NeuralOntologyDatasetBuilder(ontology_dir)

    # Build dataset
    examples = builder.build_dataset()

    if not examples:
        print("❌ No training examples found!")
        sys.exit(1)

    # Statistics
    stats = builder.get_statistics()
    print(f"\n📊 Dataset Statistics:")
    print(f"  Total examples: {stats['total_examples']}")
    print(f"  Platforms: {', '.join(stats['platforms'].keys())}")
    print(f"  Domains: {', '.join(stats['domains'].keys())}")
    print(f"  Avg concepts/example: {stats['avg_concepts_per_example']:.1f}")
    print(f"  Avg relations/example: {stats['avg_relations_per_example']:.1f}")

    # Save
    print(f"\n💾 Saving dataset...")
    builder.save_pytorch_dataset(output_dir)

    print(f"\n✅ Dataset build complete!")
    print(f"   Output: {output_dir}")
    print(f"\n🎓 Ready for GNN training!")


if __name__ == '__main__':
    main()
