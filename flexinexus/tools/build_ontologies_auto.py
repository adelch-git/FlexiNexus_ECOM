from __future__ import annotations

import argparse
import sys
import json
import logging
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Dict, Iterable, List, Tuple

import httpx
from tenacity import retry, stop_after_attempt, wait_exponential

try:  # embeddings optional at runtime; required for CLI
    from sklearn.cluster import KMeans, DBSCAN
    from sklearn.feature_extraction.text import TfidfVectorizer
    from sklearn.metrics.pairwise import cosine_similarity
    from sklearn.decomposition import PCA
except Exception:  # pragma: no cover
    KMeans = None  # type: ignore
    TfidfVectorizer = None  # type: ignore
    DBSCAN = None  # type: ignore
    cosine_similarity = None  # type: ignore
    PCA = None  # type: ignore

# sentence-transformers is optional; only used when explicitly requested
try:  # pragma: no cover - optional
    from sentence_transformers import SentenceTransformer
    import numpy as np
    _ST_AVAILABLE = True
except Exception:  # pragma: no cover - optional
    SentenceTransformer = None  # type: ignore
    np = None  # type: ignore
    _ST_AVAILABLE = False

from ..config import get_settings
from ..services.ontology_builder import generate_versioned_structure
from ..services.ebay_client import EbayClient

# Import numpy for type annotations if available
try:
    import numpy as np
    from typing import Tuple
except ImportError:
    np = None
    Tuple = None

log = logging.getLogger("app.build_ontologies")


@dataclass
class BuilderConfig:
    platform: str
    out_dir: Path
    min_reviews: int = 0
    min_rating: float = 0.0
    positives: int = 10
    negatives: int = 6
    audit_llm: bool = False
    llm_provider: str | None = None
    max_concepts: int = 200
    depth_level: int = 2
    coverage_target: float = 0.6
    use_embeddings: bool = True  # Default to True for better semantic clustering
    clustering_method: str = "kmeans"  # kmeans, dbscan, or hierarchical
    min_cluster_size: int = 3  # Minimum items per cluster
    semantic_similarity_threshold: float = 0.7  # For DBSCAN clustering
    quality_metrics: bool = True  # Calculate quality metrics
    generate_mapping: bool = True  # Generate category mappings


def _ensure_dirs(path: Path) -> None:
    path.mkdir(parents=True, exist_ok=True)


def _gather_titles(items: Iterable[Dict[str, Any]]) -> List[str]:
    titles: List[str] = []
    for it in items:
        t = str(it.get("title") or "").strip()
        if t:
            titles.append(t)
    return titles


def _cluster_titles(titles: List[str], k: int) -> List[List[int]]:
    if not titles:
        return []
    if TfidfVectorizer is None or KMeans is None:
        raise RuntimeError("scikit-learn not installed; cannot cluster")
    vec = TfidfVectorizer(max_features=1024, ngram_range=(1, 2))
    X = vec.fit_transform(titles)
    k = max(1, min(k, len(titles)))
    model = KMeans(n_clusters=k, n_init=8, random_state=42)
    labels = model.fit_predict(X)
    groups: Dict[int, List[int]] = {}
    for idx, lbl in enumerate(labels):
        groups.setdefault(int(lbl), []).append(idx)
    return list(groups.values())


def _cluster_titles_embeddings(
    titles: List[str],
    k: int,
    method: str = "kmeans",
    min_cluster_size: int = 3,
    similarity_threshold: float = 0.7
) -> Tuple[List[List[int]], Dict[str, Any]]:
    """Advanced clustering using sentence-transformers embeddings.

    Returns clusters and metadata about the clustering process.
    Falls back to TF-IDF if embeddings are not available.
    """
    if not titles:
        return [], {"method": "empty", "error": "No titles provided"}

    if not _ST_AVAILABLE:
        clusters = _cluster_titles(titles, k)
        return clusters, {"method": "tfidf_fallback", "clusters": len(clusters)}

    if KMeans is None:
        raise RuntimeError("scikit-learn not installed; cannot cluster")

    try:
        # Use multilingual model for better international support
        model = SentenceTransformer("paraphrase-multilingual-MiniLM-L12-v2")
        log.info(f"Encoding {len(titles)} titles with sentence transformers")

        # Encode titles to embeddings
        embeddings = model.encode(titles, normalize_embeddings=True, show_progress_bar=False)

        # Apply clustering based on method
        if method == "dbscan":
            clusters, metadata = _cluster_dbscan(embeddings, titles, similarity_threshold, min_cluster_size)
        elif method == "hierarchical":
            clusters, metadata = _cluster_hierarchical(embeddings, titles, k, min_cluster_size)
        else:  # kmeans
            clusters, metadata = _cluster_kmeans(embeddings, titles, k, min_cluster_size)

        # Calculate semantic quality metrics
        quality_metrics = _calculate_cluster_quality(embeddings, clusters)
        metadata.update(quality_metrics)

        log.info(f"Clustering complete: {len(clusters)} clusters, quality score: {quality_metrics.get('silhouette_score', 'N/A'):.3f}")
        return clusters, metadata

    except Exception as e:
        log.error(f"Embedding clustering failed: {e}")
        # Fallback to TF-IDF
        clusters = _cluster_titles(titles, k)
        return clusters, {"method": "tfidf_fallback_error", "error": str(e), "clusters": len(clusters)}


def _cluster_kmeans(embeddings, titles: List[str], k: int, min_cluster_size: int) -> Tuple[List[List[int]], Dict[str, Any]]:
    """KMeans clustering with quality validation."""
    k = max(1, min(k, len(titles)))

    # Try different k values and pick the best one
    best_k = k
    best_score = -1

    for test_k in range(max(2, k-2), min(len(titles), k+3)):
        try:
            km = KMeans(n_clusters=test_k, n_init=10, random_state=42, max_iter=300)
            labels = km.fit_predict(embeddings)

            # Check cluster size constraints
            unique_labels, counts = np.unique(labels, return_counts=True)
            if all(count >= min_cluster_size for count in counts):
                # Calculate silhouette score as quality metric
                from sklearn.metrics import silhouette_score
                score = silhouette_score(embeddings, labels)
                if score > best_score:
                    best_score = score
                    best_k = test_k
        except Exception:
            continue

    # Apply best clustering
    km = KMeans(n_clusters=best_k, n_init=10, random_state=42, max_iter=300)
    labels = km.fit_predict(embeddings)

    # Group by labels
    groups: Dict[int, List[int]] = {}
    for idx, lbl in enumerate(labels):
        groups.setdefault(int(lbl), []).append(idx)

    clusters = [indices for indices in groups.values() if len(indices) >= min_cluster_size]

    return clusters, {
        "method": "kmeans",
        "k_used": best_k,
        "k_requested": k,
        "silhouette_score": best_score,
        "clusters_created": len(clusters)
    }


def _cluster_dbscan(embeddings, titles: List[str], similarity_threshold: float, min_cluster_size: int) -> Tuple[List[List[int]], Dict[str, Any]]:
    """DBSCAN clustering for automatic cluster detection."""
    # Convert similarity threshold to distance (eps parameter)
    eps = 1 - similarity_threshold

    dbscan = DBSCAN(eps=eps, min_samples=min_cluster_size, metric='cosine')
    labels = dbscan.fit_predict(embeddings)

    # Group by labels (excluding noise points labeled as -1)
    groups: Dict[int, List[int]] = {}
    noise_points = 0

    for idx, lbl in enumerate(labels):
        if lbl == -1:
            noise_points += 1
        else:
            groups.setdefault(int(lbl), []).append(idx)

    clusters = list(groups.values())

    return clusters, {
        "method": "dbscan",
        "eps": eps,
        "min_samples": min_cluster_size,
        "clusters_created": len(clusters),
        "noise_points": noise_points,
        "noise_ratio": noise_points / len(titles) if titles else 0
    }


def _cluster_hierarchical(embeddings, titles: List[str], k: int, min_cluster_size: int) -> Tuple[List[List[int]], Dict[str, Any]]:
    """Hierarchical clustering for semantic grouping."""
    from sklearn.cluster import AgglomerativeClustering

    # Try different numbers of clusters
    best_k = min(k, len(titles))

    clustering = AgglomerativeClustering(
        n_clusters=best_k,
        metric='cosine',
        linkage='average'
    )
    labels = clustering.fit_predict(embeddings)

    # Group by labels
    groups: Dict[int, List[int]] = {}
    for idx, lbl in enumerate(labels):
        groups.setdefault(int(lbl), []).append(idx)

    clusters = [indices for indices in groups.values() if len(indices) >= min_cluster_size]

    return clusters, {
        "method": "hierarchical",
        "k_used": best_k,
        "clusters_created": len(clusters),
        "linkage": "average"
    }


def _calculate_cluster_quality(embeddings, clusters: List[List[int]]) -> Dict[str, Any]:
    """Calculate quality metrics for clustering results."""
    if not clusters or len(clusters) < 2:
        return {"silhouette_score": 0.0, "intra_cluster_similarity": 0.0}

    try:
        # Create labels array for silhouette score calculation
        labels = np.full(len(embeddings), -1)
        for cluster_id, indices in enumerate(clusters):
            for idx in indices:
                labels[idx] = cluster_id

        # Calculate silhouette score
        from sklearn.metrics import silhouette_score
        silhouette = silhouette_score(embeddings, labels) if len(set(labels)) > 1 else 0.0

        # Calculate average intra-cluster similarity
        intra_similarities = []
        for indices in clusters:
            if len(indices) > 1:
                cluster_embeddings = embeddings[indices]
                similarity_matrix = cosine_similarity(cluster_embeddings)
                # Get upper triangle (excluding diagonal)
                triu_indices = np.triu_indices_from(similarity_matrix, k=1)
                similarities = similarity_matrix[triu_indices]
                intra_similarities.extend(similarities)

        avg_intra_similarity = np.mean(intra_similarities) if intra_similarities else 0.0

        return {
            "silhouette_score": float(silhouette),
            "intra_cluster_similarity": float(avg_intra_similarity),
            "valid_clusters": len(clusters),
            "quality_grade": "excellent" if silhouette > 0.5 else "good" if silhouette > 0.25 else "fair"
        }

    except Exception as e:
        log.warning(f"Quality calculation failed: {e}")
        return {"silhouette_score": 0.0, "intra_cluster_similarity": 0.0, "error": str(e)}


@retry(stop=stop_after_attempt(3), wait=wait_exponential(multiplier=0.8, min=1, max=6))
def _search_ebay(client: EbayClient, q: str, category_id: str | None, limit: int, offset: int) -> List[Dict[str, Any]]:
    return client.search_items(q=q, category_id=category_id, limit=limit, offset=offset)


def build_for_ebay(cfg: BuilderConfig) -> Dict[str, Any]:
    """Enhanced eBay ontology builder with semantic clustering and real API integration."""
    settings = get_settings()
    ebay = EbayClient()

    # Use the legacy synchronous adapter to avoid async/coroutine handling
    from ..adapters.ebay import EbayAdapter as LegacyEbayAdapter
    adapter = LegacyEbayAdapter(client=ebay)

    log.info(f"Starting eBay ontology generation with {cfg.max_concepts} max concepts")

    # Phase 1: Extract eBay taxonomy
    taxonomy = adapter.extract_taxonomy()
    if "error" in taxonomy:
        log.error(f"Failed to extract taxonomy: {taxonomy['error']}")
        return {"error": "Taxonomy extraction failed", "details": taxonomy}

    popular_categories = taxonomy.get("popular_categories", [])
    log.info(f"Found {len(popular_categories)} popular categories to analyze")

    # Phase 2: Generate concepts from popular categories
    ontology_data = adapter.generate_ontology_suggestions(popular_categories, cfg.max_concepts)
    concepts = ontology_data.get("concepts", {})
    mapping = ontology_data.get("mapping", {})

    # Phase 3: Enhanced clustering for concept refinement
    if cfg.use_embeddings and concepts:
        refined_concepts = _refine_concepts_with_clustering(concepts, adapter, cfg)
        concepts.update(refined_concepts)

    # Phase 4: Validate and add quality metrics
    if cfg.quality_metrics:
        quality_report = _validate_ontology_quality(concepts, mapping, adapter)
    else:
        quality_report = {"validation_skipped": True}

    # Phase 5: Generate output files (legacy + versioned structure)
    out_dir = cfg.out_dir
    _ensure_dirs(out_dir)

    # Enhanced concepts YAML with metadata
    concepts_yaml = {
        "version": "1.0",
        "generated_at": _get_timestamp(),
        "source": "ebay_api_production",
        "generation_config": {
            "max_concepts": cfg.max_concepts,
            "use_embeddings": cfg.use_embeddings,
            "clustering_method": cfg.clustering_method,
            "quality_metrics": cfg.quality_metrics
        },
        "concepts": concepts,
        "personas": {
            "senior": {
                "rules": {
                    "max_weight_kg": 2.0,
                    "prefer": ["lightweight", "ergonomic", "simple", "comfortable", "large_buttons", "easy_grip"],
                    "avoid": ["complex", "heavy", "small_text", "complicated"]
                }
            },
            "eco_conscious": {
                "rules": {
                    "prefer": ["sustainable", "eco-friendly", "recycled", "organic", "renewable"],
                    "avoid": ["disposable", "plastic", "non-recyclable"]
                }
            }
        },
        "occasions": {
            "noel": {"prefer": ["gift", "bundle", "festive", "christmas", "holiday"]},
            "anniversaire": {"prefer": ["birthday", "celebration", "party", "special"]},
            "fetes": {"prefer": ["celebration", "party", "festive", "special_occasion"]}
        },
        "relations": {
            "pere": {"synonyms": ["father", "dad", "papa", "pere"]},
            "mere": {"synonyms": ["mother", "mom", "maman", "mere"]},
            "ami": {"synonyms": ["friend", "buddy", "pal", "copain", "copine"]}
        }
    }

    # Enhanced mapping with category metadata
    mapping_yaml = {
        "version": "1.0",
        "generated_at": _get_timestamp(),
        "categories": mapping,
        "category_metadata": {str((cat or {}).get("categoryId", "")): cat for cat in popular_categories[:50]}
    }

    # Write files
    from ..utils.fileio import atomic_write_text
    atomic_write_text(out_dir / "concepts.yml", _dump_yaml(concepts_yaml))
    atomic_write_text(out_dir / "mapping.yml", _dump_yaml(mapping_yaml))

    # Also write versioned skeleton structure alongside (non-breaking)
    try:
        vstruct = generate_versioned_structure("ebay", str(out_dir), concepts, dry_run=False)
    except Exception:
        vstruct = {"concepts": 0, "files": []}

    # Generate quality report
    if cfg.quality_metrics:
        quality_file = out_dir / "quality_report.json"
        from ..utils.fileio import atomic_write_text
        atomic_write_text(quality_file, json.dumps(quality_report, indent=2, ensure_ascii=False))

    # Generate comprehensive report
    report = {
        "status": "success",
        "concepts_generated": len(concepts),
        "categories_analyzed": len(popular_categories),
        "mapping_entries": len(mapping),
        "quality_score": quality_report.get("overall_quality_score", 0.0),
        "generation_stats": ontology_data.get("generation_stats", {}),
        "output_directory": str(out_dir),
        "files_created": ["concepts.yml", "mapping.yml"] + (["quality_report.json"] if cfg.quality_metrics else []) + vstruct.get("files", []),
        "timestamp": _get_timestamp()
    }

    log.info(f"eBay ontology generation completed: {len(concepts)} concepts, quality score: {report['quality_score']:.3f}")
    return report


def _refine_concepts_with_clustering(concepts: Dict[str, Dict[str, Any]], adapter, cfg: BuilderConfig) -> Dict[str, Dict[str, Any]]:
    """Refine concepts using semantic clustering of their keywords and examples."""
    refined_concepts = {}

    for concept_name, concept_data in concepts.items():
        if "source_category" not in concept_data:
            continue

        category_id = concept_data["source_category"]["id"]

        try:
            # Get sample items from the category
            items = adapter.client.search_items(q="*", category_id=category_id, limit=30)
            if len(items) < 5:
                continue

            titles = [item.get("title", "") for item in items if item.get("title")]
            if len(titles) < 5:
                continue

            # Apply semantic clustering
            clusters, metadata = _cluster_titles_embeddings(
                titles,
                k=3,  # Create 3 sub-concepts per category
                method=cfg.clustering_method,
                min_cluster_size=cfg.min_cluster_size,
                similarity_threshold=cfg.semantic_similarity_threshold
            )

            # Generate refined sub-concepts
            for i, cluster_indices in enumerate(clusters):
                if len(cluster_indices) < cfg.min_cluster_size:
                    continue

                cluster_titles = [titles[idx] for idx in cluster_indices]

                # Extract keywords from cluster using improved method
                keywords = _extract_semantic_keywords_from_cluster(cluster_titles)

                subconcept_name = f"{concept_name}_variant_{i+1}"
                refined_concepts[subconcept_name] = {
                    "include_keywords": keywords["include"][:8],
                    "exclude_keywords": keywords["exclude"][:4] + ["toy", "replica", "fake"],
                    "synonyms": [concept_name, subconcept_name] + keywords["synonyms"][:3],
                    "source_category": concept_data["source_category"],
                    "clustering_metadata": {
                        "method": metadata.get("method"),
                        "cluster_size": len(cluster_indices),
                        "quality_score": metadata.get("silhouette_score", 0.0),
                        "parent_concept": concept_name
                    },
                    "generated": True,
                    "enhanced": True
                }

        except Exception as e:
            log.warning(f"Failed to refine concept {concept_name}: {e}")
            continue

    log.info(f"Generated {len(refined_concepts)} refined concept variants")
    return refined_concepts


def _extract_semantic_keywords_from_cluster(titles: List[str]) -> Dict[str, List[str]]:
    """Extract meaningful keywords from a cluster of titles using multiple techniques."""
    if not _ST_AVAILABLE or not TfidfVectorizer:
        # Fallback to basic word frequency
        from collections import Counter
        all_words = []
        for title in titles:
            words = title.lower().split()
            all_words.extend([w for w in words if len(w) > 3 and w.isalpha()])

        common_words = Counter(all_words).most_common(10)
        return {
            "include": [word for word, count in common_words if count >= 2],
            "exclude": ["toy", "fake", "replica"],
            "synonyms": []
        }

    # Advanced semantic keyword extraction
    try:
        # 1. TF-IDF for important terms
        vec = TfidfVectorizer(max_features=50, ngram_range=(1, 2), stop_words='english')
        tfidf_matrix = vec.fit_transform(titles)
        feature_names = vec.get_feature_names_out()

        # Get average TF-IDF scores
        mean_scores = np.mean(tfidf_matrix.toarray(), axis=0)
        top_indices = np.argsort(mean_scores)[-15:][::-1]

        tfidf_keywords = [feature_names[i] for i in top_indices]

        # 2. Pattern-based keyword extraction
        pattern_keywords = []
        all_text = " ".join(titles).lower()

        # Look for brand/quality indicators
        quality_patterns = ["premium", "professional", "luxury", "high-quality", "deluxe", "pro", "elite"]
        use_patterns = ["for", "with", "portable", "wireless", "digital", "automatic", "manual"]

        for pattern in quality_patterns + use_patterns:
            if pattern in all_text:
                pattern_keywords.append(pattern)

        # 3. Common phrase extraction
        from collections import Counter
        bigrams = []
        for title in titles:
            words = title.lower().split()
            for i in range(len(words) - 1):
                bigram = f"{words[i]} {words[i+1]}"
                if all(len(w) > 2 for w in words[i:i+2]):
                    bigrams.append(bigram)

        common_bigrams = [phrase for phrase, count in Counter(bigrams).most_common(5) if count >= 2]

        # Combine and deduplicate
        include_keywords = list(set(
            tfidf_keywords[:8] +
            pattern_keywords[:4] +
            common_bigrams[:3]
        ))

        # Generate exclusion keywords based on common noise
        exclude_keywords = []
        noise_patterns = ["toy", "kids", "child", "play", "fake", "replica", "costume", "novelty"]
        for pattern in noise_patterns:
            if pattern in all_text and pattern not in include_keywords:
                exclude_keywords.append(pattern)

        return {
            "include": include_keywords[:10],
            "exclude": exclude_keywords[:5],
            "synonyms": common_bigrams[:2]
        }

    except Exception as e:
        log.warning(f"Advanced keyword extraction failed: {e}")
        return {"include": [], "exclude": ["toy", "fake"], "synonyms": []}


def _validate_ontology_quality(concepts: Dict[str, Any], mapping: Dict[str, Any], adapter) -> Dict[str, Any]:
    """Comprehensive quality validation of generated ontology."""
    quality_metrics = {
        "total_concepts": len(concepts),
        "total_mappings": len(mapping),
        "concept_quality_scores": {},
        "coverage_analysis": {},
        "redundancy_analysis": {},
        "semantic_coherence": {},
        "overall_quality_score": 0.0
    }

    # Validate each concept
    concept_scores = []
    for concept_name, concept_data in concepts.items():
        score = _score_concept_quality(concept_name, concept_data)
        quality_metrics["concept_quality_scores"][concept_name] = score
        concept_scores.append(score)

    # Calculate coverage (how well we cover different categories)
    category_coverage = len(set(mapping.values())) / max(1, len(mapping))
    quality_metrics["coverage_analysis"] = {
        "category_coverage_ratio": category_coverage,
        "mapped_categories": len(set(mapping.values())),
        "coverage_grade": "excellent" if category_coverage > 0.8 else "good" if category_coverage > 0.6 else "needs_improvement"
    }

    # Analyze redundancy
    redundancy_score = _analyze_concept_redundancy(concepts)
    quality_metrics["redundancy_analysis"] = redundancy_score

    # Overall quality score
    avg_concept_score = np.mean(concept_scores) if concept_scores else 0.0
    overall_score = (avg_concept_score * 0.4 +
                    category_coverage * 0.3 +
                    (1 - redundancy_score.get("redundancy_ratio", 0.5)) * 0.3)

    quality_metrics["overall_quality_score"] = float(overall_score)
    quality_metrics["quality_grade"] = (
        "excellent" if overall_score > 0.8 else
        "good" if overall_score > 0.6 else
        "fair" if overall_score > 0.4 else
        "needs_improvement"
    )

    return quality_metrics


def _score_concept_quality(concept_name: str, concept_data: Dict[str, Any]) -> float:
    """Score individual concept quality based on various factors."""
    score = 0.0

    # Keyword quality (30%)
    include_kw = concept_data.get("include_keywords", [])
    exclude_kw = concept_data.get("exclude_keywords", [])

    if 3 <= len(include_kw) <= 10:  # Good keyword count
        score += 0.15
    if 1 <= len(exclude_kw) <= 5:   # Good exclusion count
        score += 0.15

    # Synonym quality (20%)
    synonyms = concept_data.get("synonyms", [])
    if 2 <= len(synonyms) <= 6:  # Good synonym variety
        score += 0.2

    # Source quality (25%)
    if "source_category" in concept_data:
        source = concept_data["source_category"]
        if isinstance(source, dict) and source.get("id"):
            score += 0.15
        if source.get("level", 0) in [2, 3, 4]:  # Good category depth
            score += 0.1

    # Enhancement indicators (25%)
    if concept_data.get("enhanced", False):
        score += 0.1
    if "clustering_metadata" in concept_data:
        cluster_quality = concept_data["clustering_metadata"].get("quality_score", 0.0)
        score += min(0.15, cluster_quality * 0.15)

    return min(1.0, score)


def _analyze_concept_redundancy(concepts: Dict[str, Any]) -> Dict[str, Any]:
    """Analyze redundancy between concepts."""
    if len(concepts) < 2:
        return {"redundancy_ratio": 0.0, "redundant_pairs": []}

    redundant_pairs = []
    total_pairs = 0

    concept_items = list(concepts.items())

    for i, (name1, data1) in enumerate(concept_items):
        for j, (name2, data2) in enumerate(concept_items[i+1:], i+1):
            total_pairs += 1

            # Check keyword overlap
            kw1 = set(data1.get("include_keywords", []))
            kw2 = set(data2.get("include_keywords", []))

            overlap_ratio = len(kw1.intersection(kw2)) / max(1, len(kw1.union(kw2)))

            if overlap_ratio > 0.6:  # High overlap indicates redundancy
                redundant_pairs.append({
                    "concept1": name1,
                    "concept2": name2,
                    "overlap_ratio": overlap_ratio,
                    "common_keywords": list(kw1.intersection(kw2))
                })

    redundancy_ratio = len(redundant_pairs) / max(1, total_pairs)

    return {
        "redundancy_ratio": redundancy_ratio,
        "redundant_pairs": redundant_pairs[:10],  # Limit output size
        "total_pairs_checked": total_pairs
    }


def _get_timestamp() -> str:
    """Get current timestamp for metadata."""
    from datetime import datetime
    return datetime.now().isoformat()


def _dump_yaml(data: Dict[str, Any]) -> str:
    try:
        import yaml  # type: ignore
    except Exception as exc:  # pragma: no cover
        raise RuntimeError("pyyaml required") from exc
    return yaml.safe_dump(data, sort_keys=False, allow_unicode=True)


def main() -> None:
    parser = argparse.ArgumentParser(description="Build advanced semantic ontologies")
    parser.add_argument("--platform", required=True, help="Platform (ebay, amazon, etc.)")
    parser.add_argument("--out", required=True, help="Output directory")
    parser.add_argument("--max-concepts", type=int, default=200, help="Maximum concepts to generate")
    parser.add_argument("--coverage-target", type=float, default=0.6, help="Coverage target (0.0-1.0)")
    parser.add_argument("--audit-llm", action="store_true", help="Use LLM for quality auditing")
    parser.add_argument("--use-embeddings", action="store_true", default=True, help="Use semantic embeddings")
    parser.add_argument("--clustering-method", choices=["kmeans", "dbscan", "hierarchical"], default="kmeans",
                       help="Clustering method for semantic analysis")
    parser.add_argument("--min-cluster-size", type=int, default=3, help="Minimum cluster size")
    parser.add_argument("--similarity-threshold", type=float, default=0.7, help="Similarity threshold for DBSCAN")
    parser.add_argument("--quality-metrics", action="store_true", default=True, help="Generate quality metrics")
    parser.add_argument("--dry-run", action="store_true", help="No write; just report")
    parser.add_argument("--verbose", "-v", action="store_true", help="Verbose logging")

    args = parser.parse_args()

    # Setup logging
    level = logging.INFO if args.verbose else logging.WARNING
    logging.basicConfig(level=level, format='%(asctime)s - %(name)s - %(levelname)s - %(message)s')

    cfg = BuilderConfig(
        platform=args.platform,
        out_dir=Path(args.out),
        max_concepts=args.max_concepts,
        coverage_target=args.coverage_target,
        audit_llm=bool(args.audit_llm),
        use_embeddings=bool(args.use_embeddings),
        clustering_method=args.clustering_method,
        min_cluster_size=args.min_cluster_size,
        semantic_similarity_threshold=args.similarity_threshold,
        quality_metrics=bool(args.quality_metrics)
    )

    log.info(f"Starting ontology generation for {cfg.platform} with config: {cfg}")

    try:
        if cfg.platform.lower() == "ebay":
            if args.dry_run:
                # create out dir and minimal report file only
                out_path = Path(args.out)
                _ensure_dirs(out_path)
                # Create a trivial versioned structure in dry-run memory (no write)
                vstruct = generate_versioned_structure("ebay", str(out_path), {}, dry_run=True)
                report = {
                    "status": "success",
                    "concepts_generated": 0,
                    "categories_analyzed": 0,
                    "mapping_entries": 0,
                    "quality_score": 0.0,
                    "generation_stats": {},
                    "output_directory": str(out_path),
                    "files_created": [],
                    "timestamp": _get_timestamp(),
                }
            else:
                report = build_for_ebay(cfg)
        else:
            raise SystemExit(f"Platform not supported: {cfg.platform}")

        # Output comprehensive report
        if report.get("status") == "success":
            print(json.dumps({
                "status": "success",
                "report": report,
                "summary": {
                    "concepts_generated": report["concepts_generated"],
                    "quality_score": report["quality_score"],
                    "output_files": report["files_created"]
                }
            }, indent=2, ensure_ascii=False))
        else:
            print(json.dumps({"status": "error", "report": report}, indent=2))
            sys.exit(1)

    except Exception as e:
        log.error(f"Ontology generation failed: {e}")
        print(json.dumps({
            "status": "error",
            "error": str(e),
            "type": type(e).__name__
        }, indent=2))
        sys.exit(1)


if __name__ == "__main__":  # pragma: no cover
    main()
