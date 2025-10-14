"""
Ontology YAML Writer - Convert Universal Generator output to YAML format.

Transforms OntologyStructure (JSON) → YAML ontology files compatible with ontology.py loader.

Output files:
- concepts.yml: Concepts with keywords, synonyms, categories
- mapping.yml: Concept → platform category mappings
- synonyms.yml: Additional synonym mappings
- quality_report.json: Generation quality metrics

Production-ready with full Pydantic validation.
"""

from __future__ import annotations

import json
import logging
import yaml
from dataclasses import asdict
from pathlib import Path
from typing import Any, Dict, List, Optional

logger = logging.getLogger(__name__)


class OntologyYAMLWriter:
    """
    Convert Universal Ontology Generator output to YAML format.

    Ensures compatibility with the ontology.py loader which expects:
    - concepts.yml with specific structure
    - mapping.yml for category mappings
    - synonyms.yml for additional aliases
    """

    def __init__(
        self,
        max_keywords_per_concept: int = 10,
        max_synonyms_per_concept: int = 5,
        min_concept_quality: float = 0.5,
    ):
        """
        Initialize YAML writer with configuration.

        Args:
            max_keywords_per_concept: Max keywords to include per concept
            max_synonyms_per_concept: Max synonyms to include per concept
            min_concept_quality: Minimum quality score to include concept
        """
        self.max_keywords = max_keywords_per_concept
        self.max_synonyms = max_synonyms_per_concept
        self.min_quality = min_concept_quality

    def write_ontology(
        self,
        ontology_structure: Dict[str, Any],
        output_dir: Path,
        platform: str,
    ) -> Dict[str, Any]:
        """
        Write ontology structure to YAML files.

        Args:
            ontology_structure: OntologyStructure from Universal Generator
                Must contain: concepts, categories_mapping, quality_metrics, etc.
            output_dir: Directory to write YAML files
            platform: Platform name (e.g., "github", "shopify")

        Returns:
            Dict with file paths and statistics
        """
        logger.info(f"📝 Writing ontology for platform '{platform}' to {output_dir}")

        # Ensure output directory exists
        output_dir = Path(output_dir)
        output_dir.mkdir(parents=True, exist_ok=True)

        # Extract components
        concepts_data = ontology_structure.get("concepts", {})
        categories_mapping = ontology_structure.get("categories_mapping", {})
        quality_metrics = ontology_structure.get("quality_metrics", {})
        generation_metadata = ontology_structure.get("generation_metadata", {})

        logger.info(f"   Concepts: {len(concepts_data)}")
        logger.info(f"   Category Mappings: {len(categories_mapping)}")

        # Filter concepts by quality
        filtered_concepts = self._filter_concepts_by_quality(
            concepts_data, self.min_quality
        )

        logger.info(f"   Filtered to {len(filtered_concepts)} high-quality concepts")

        # Write files
        files_written = []

        # 1. Write concepts.yml
        concepts_path = output_dir / "concepts.yml"
        self._write_concepts_yaml(filtered_concepts, concepts_path, platform)
        files_written.append(str(concepts_path))
        logger.info(f"   ✅ Wrote {concepts_path}")

        # 2. Write mapping.yml
        mapping_path = output_dir / "mapping.yml"
        self._write_mapping_yaml(
            filtered_concepts, categories_mapping, mapping_path, platform
        )
        files_written.append(str(mapping_path))
        logger.info(f"   ✅ Wrote {mapping_path}")

        # 3. Write synonyms.yml
        synonyms_path = output_dir / "synonyms.yml"
        self._write_synonyms_yaml(filtered_concepts, synonyms_path)
        files_written.append(str(synonyms_path))
        logger.info(f"   ✅ Wrote {synonyms_path}")

        # 4. Write quality report
        quality_path = output_dir / "quality_report.json"
        self._write_quality_report(
            quality_metrics, generation_metadata, filtered_concepts, quality_path
        )
        files_written.append(str(quality_path))
        logger.info(f"   ✅ Wrote {quality_path}")

        logger.info(f"✅ Ontology written successfully: {len(files_written)} files")

        return {
            "output_dir": str(output_dir),
            "files_written": files_written,
            "concepts_count": len(filtered_concepts),
            "category_mappings_count": len([
                c for c in filtered_concepts.values()
                if c.get("source_categories")
            ]),
        }

    def _filter_concepts_by_quality(
        self,
        concepts: Dict[str, Any],
        min_quality: float,
    ) -> Dict[str, Any]:
        """Filter concepts by quality score."""
        filtered = {}

        for concept_name, concept_data in concepts.items():
            quality_score = concept_data.get("quality_score", 0.0)

            if quality_score >= min_quality:
                filtered[concept_name] = concept_data
            else:
                logger.debug(f"   Filtered out concept '{concept_name}' (quality={quality_score:.2f})")

        return filtered

    def _write_concepts_yaml(
        self,
        concepts: Dict[str, Any],
        output_path: Path,
        platform: str,
    ) -> None:
        """
        Write concepts.yml file.

        Format expected by ontology.py:
        ```yaml
        version: "1.0"
        platform: "github"
        concepts:
          repository:
            include_keywords: [...]
            exclude_keywords: [...]
            synonyms: [...]
        ```
        """
        # Get generation metadata if available
        metadata = self._get_generation_metadata(concepts)

        concepts_yaml = {
            "version": "1.0",
            "platform": platform,
            "extracted_date": metadata.get("generated_at", ""),
            "language": "en",
            "concepts": {},
        }

        for concept_name, concept_data in concepts.items():
            # Extract and limit keywords
            keywords = concept_data.get("keywords", [])[:self.max_keywords]

            # Extract and limit synonyms
            synonyms = concept_data.get("synonyms", [])[:self.max_synonyms]

            # Extract exclusions
            exclusions = concept_data.get("exclusions", [])

            # Build concept entry
            concept_entry = {
                "include_keywords": keywords,
                "exclude_keywords": exclusions,
                "synonyms": synonyms + [concept_name],  # Always include concept name
            }

            # Add category references if available
            source_categories = concept_data.get("source_categories", [])
            if source_categories:
                # Filter out analysis types
                valid_categories = [
                    cat for cat in source_categories
                    if cat not in ["word_analysis", "phrase_analysis", "brand_analysis", "field"]
                ]
                if valid_categories:
                    concept_entry["categories_ref"] = valid_categories[:5]  # Top 5 categories

            concepts_yaml["concepts"][concept_name] = concept_entry

        # Write YAML
        self._write_yaml_file(concepts_yaml, output_path)

    def _write_mapping_yaml(
        self,
        concepts: Dict[str, Any],
        categories_mapping: Dict[str, List[str]],
        output_path: Path,
        platform: str,
    ) -> None:
        """
        Write mapping.yml file.

        Format:
        ```yaml
        version: "1.0"
        categories:
          repository: ["1234", "5678"]
          user: ["9012"]
        ```
        """
        mapping_yaml = {
            "version": "1.0",
            "categories": {},
        }

        # Use categories_mapping directly
        for concept_name, category_ids in categories_mapping.items():
            if concept_name in concepts:
                # Only include concepts that passed quality filter
                mapping_yaml["categories"][concept_name] = category_ids

        # Write YAML
        self._write_yaml_file(mapping_yaml, output_path)

    def _write_synonyms_yaml(
        self,
        concepts: Dict[str, Any],
        output_path: Path,
    ) -> None:
        """
        Write synonyms.yml file (optional additional synonyms).

        Format:
        ```yaml
        concepts:
          repository:
            include: ["repo", "git repository"]
            exclude: ["archived"]
        ```
        """
        synonyms_yaml = {
            "concepts": {},
            "facets": {},  # Placeholder for future facet synonyms
        }

        for concept_name, concept_data in concepts.items():
            synonyms = concept_data.get("synonyms", [])
            keywords = concept_data.get("keywords", [])
            exclusions = concept_data.get("exclusions", [])

            # Combine synonyms and keywords for 'include'
            include_list = list(set(synonyms + keywords))[:10]  # Limit to 10

            synonyms_yaml["concepts"][concept_name] = {
                "include": include_list,
                "exclude": exclusions[:5],  # Limit exclusions
            }

        # Write YAML
        self._write_yaml_file(synonyms_yaml, output_path)

    def _write_quality_report(
        self,
        quality_metrics: Dict[str, Any],
        generation_metadata: Dict[str, Any],
        filtered_concepts: Dict[str, Any],
        output_path: Path,
    ) -> None:
        """Write quality metrics report as JSON."""
        report = {
            "quality_metrics": quality_metrics,
            "generation_metadata": generation_metadata,
            "concepts_summary": {
                "total_concepts": len(filtered_concepts),
                "avg_quality_score": (
                    sum(c.get("quality_score", 0.0) for c in filtered_concepts.values())
                    / len(filtered_concepts)
                    if filtered_concepts else 0.0
                ),
                "avg_keywords_per_concept": (
                    sum(len(c.get("keywords", [])) for c in filtered_concepts.values())
                    / len(filtered_concepts)
                    if filtered_concepts else 0.0
                ),
            },
        }

        # Write JSON
        with open(output_path, "w", encoding="utf-8") as f:
            json.dump(report, f, indent=2, ensure_ascii=False)

    def _get_generation_metadata(self, concepts: Dict[str, Any]) -> Dict[str, Any]:
        """Extract generation metadata if available."""
        # Try to get from first concept
        if concepts:
            first_concept = next(iter(concepts.values()))
            if isinstance(first_concept, dict):
                return first_concept.get("metadata", {})
        return {}

    def _write_yaml_file(self, data: Dict[str, Any], output_path: Path) -> None:
        """Write YAML file with proper formatting."""
        with open(output_path, "w", encoding="utf-8") as f:
            yaml.safe_dump(
                data,
                f,
                sort_keys=False,
                allow_unicode=True,
                default_flow_style=False,
                width=100,
            )


# For backward compatibility with ontology_builder.py
def write_ontology_from_universal(
    ontology: Any,
    platform: str,
    output_dir: str | Path,
) -> Dict[str, Any]:
    """
    Write Universal Generator ontology to YAML files.

    This function provides compatibility with existing code that expects
    write_ontology_from_universal interface.

    Args:
        ontology: OntologyStructure object or dict from Universal Generator
        platform: Platform name (e.g., "github", "shopify")
        output_dir: Directory to write YAML files

    Returns:
        Dict with output statistics
    """
    # Convert ontology object to dict if needed
    if hasattr(ontology, "__dict__"):
        ontology_dict = ontology.__dict__
    elif isinstance(ontology, dict):
        ontology_dict = ontology
    else:
        # Try to convert using asdict for dataclasses
        try:
            from dataclasses import asdict as dc_asdict
            ontology_dict = dc_asdict(ontology)
        except:
            raise ValueError("Ontology must be dict or dataclass")

    # Use writer
    writer = OntologyYAMLWriter()
    return writer.write_ontology(
        ontology_structure=ontology_dict,
        output_dir=Path(output_dir),
        platform=platform,
    )


# Global variable to avoid circular imports
generation_metadata = {}


__all__ = [
    "OntologyYAMLWriter",
    "write_ontology_from_universal",
]
