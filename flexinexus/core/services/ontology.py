from __future__ import annotations

import logging
import re
from dataclasses import dataclass, field
from pathlib import Path
from typing import Dict, Iterable, List, Optional, Set, Tuple

import yaml

from ..config import get_settings
from ..models.slots import SlotResponse
from ..utils.normalizer import slugify

logger = logging.getLogger("app.ontology")

_RUNTIME: Optional["OntologyRuntime"] = None
_DELTA_FACETS: set[str] = set()
# Platform-level caches for optional files
_PLATFORM_SYNONYMS: dict[str, dict[str, list[str]]] = {}
_PLATFORM_PRUNE: dict[str, dict[str, object]] = {}


@dataclass
class ConceptConfig:
    name: str
    categories_ref: List[str] = field(default_factory=list)
    include_keywords: List[str] = field(default_factory=list)
    exclude_keywords: List[str] = field(default_factory=list)
    generated_refs: List[str] = field(default_factory=list)


@dataclass
class PersonaConfig:
    name: str
    prefer: List[str] = field(default_factory=list)
    avoid: List[str] = field(default_factory=list)
    max_weight_kg: Optional[float] = None


@dataclass
class OccasionConfig:
    name: str
    prefer_keywords: List[str] = field(default_factory=list)
    boost_categories: List[str] = field(default_factory=list)


@dataclass
class GeneratedCategory:
    name: str
    browse_nodes: List[int] = field(default_factory=list)
    include_keywords: List[str] = field(default_factory=list)
    exclude_keywords: List[str] = field(default_factory=list)
    attributes_prefer: List[str] = field(default_factory=list)
    attributes_avoid: List[str] = field(default_factory=list)


@dataclass
class OntologyRuntime:
    concepts: Dict[str, ConceptConfig]
    concept_aliases: Dict[str, str]
    relations: Dict[str, str]
    occasions: Dict[str, str]
    personas: Dict[str, PersonaConfig]
    occasion_rules: Dict[str, OccasionConfig]
    generated: Dict[str, GeneratedCategory]

    def detect_concepts(self, text: str) -> List[str]:
        lowered = text.lower()
        found: Set[str] = set()
        for alias, name in self.concept_aliases.items():
            if alias in lowered:
                found.add(name)
        return sorted(found)

    def detect_relation(self, text: str) -> Optional[str]:
        lowered = text.lower()
        for alias, relation in self.relations.items():
            if alias in lowered:
                return relation
        return None

    def detect_occasion(self, text: str) -> Optional[str]:
        lowered = text.lower()
        for alias, occasion in self.occasions.items():
            if alias in lowered:
                return occasion
        return None

    def map_slots_to_amazon(self, slots: SlotResponse) -> Dict[str, object]:
        concepts: List[str] = []
        for interest in slots.interests:
            alias = interest.lower()
            if alias in self.concept_aliases:
                concepts.append(self.concept_aliases[alias])
        concepts = sorted(set(concepts))

        browse_nodes: Set[int] = set()
        keywords_inc: List[str] = []
        keywords_exc: List[str] = []

        def extend_unique(target: List[str], items: Iterable[str]) -> None:
            for item in items:
                if item and item not in target:
                    target.append(item)

        for concept_name in concepts:
            config = self.concepts.get(concept_name)
            if not config:
                continue
            extend_unique(keywords_inc, config.include_keywords)
            extend_unique(keywords_exc, config.exclude_keywords)
            for ref in config.categories_ref + config.generated_refs:
                gen = self.generated.get(ref)
                if not gen:
                    continue
                for node in gen.browse_nodes:
                    browse_nodes.add(node)
                extend_unique(keywords_inc, gen.include_keywords)
                extend_unique(keywords_exc, gen.exclude_keywords)
                extend_unique(keywords_inc, gen.attributes_prefer)
                extend_unique(keywords_exc, gen.attributes_avoid)

        if slots.occasion and slots.occasion in self.occasion_rules:
            occ = self.occasion_rules[slots.occasion]
            extend_unique(keywords_inc, occ.prefer_keywords)
            for ref in occ.boost_categories:
                gen = self.generated.get(ref)
                if not gen:
                    continue
                for node in gen.browse_nodes:
                    browse_nodes.add(node)

        persona_key = self._determine_persona_key(slots)
        persona_policy: Optional[Dict[str, object]] = None
        if persona_key and persona_key in self.personas:
            persona_cfg = self.personas[persona_key]
            persona_policy = {
                "prefer": persona_cfg.prefer,
                "avoid": persona_cfg.avoid,
                "max_weight_kg": persona_cfg.max_weight_kg,
            }
            extend_unique(keywords_inc, persona_cfg.prefer)
            extend_unique(keywords_exc, persona_cfg.avoid)

        return {
            "concepts": concepts,
            "browse_nodes": sorted(browse_nodes),
            "keywords_inc": keywords_inc,
            "keywords_exc": keywords_exc,
            "policy": {
                "min_rating": 4.2,
                "min_reviews": 50,
                "persona": persona_policy,
                "occasion": slots.occasion,
            },
        }

    def _determine_persona_key(self, slots: SlotResponse) -> Optional[str]:
        if "senior" in slots.constraints:
            return "senior"
        if slots.age is not None and slots.age >= 60:
            return "senior"
        return None


def default_ontology() -> OntologyRuntime:
    global _RUNTIME
    if _RUNTIME is None:
        warmup_ontology()
    if _RUNTIME is None:
        _RUNTIME = OntologyRuntime(
            concepts={},
            concept_aliases={},
            relations={
                "pere": "pere",
                "mere": "mere",
                "maman": "mere",
                "papa": "pere",
                "father": "pere",
                "mother": "mere",
                "ami": "ami",
                "friend": "ami",
            },
            occasions={
                "noel": "noel",
                "christmas": "noel",
                "anniversaire": "anniversaire",
                "birthday": "anniversaire",
            },
            personas={},
            occasion_rules={},
            generated={},
        )
    return _RUNTIME


def detect_interests(text: str, ontology: Optional[OntologyRuntime] = None) -> List[str]:
    ont = ontology or default_ontology()
    return ont.detect_concepts(text)


def detect_recipient(text: str, ontology: Optional[OntologyRuntime] = None) -> Optional[str]:
    ont = ontology or default_ontology()
    return ont.detect_relation(text)


def detect_occasion(text: str, ontology: Optional[OntologyRuntime] = None) -> Optional[str]:
    ont = ontology or default_ontology()
    return ont.detect_occasion(text)


def set_runtime_ontology(ontology: OntologyRuntime) -> None:
    global _RUNTIME
    _RUNTIME = ontology


def warmup_ontology(ontology_dir: Optional[str] = None, generated_dir: Optional[str] = None) -> Optional[OntologyRuntime]:
    base_dir = _resolve_base_dir(ontology_dir)
    gen_dir = _resolve_generated_dir(generated_dir or "generated")
    if base_dir is None:
        logger.warning("ontology.base_missing")
        return None
    try:
        runtime = _load_ontology(base_dir, gen_dir)
        set_runtime_ontology(runtime)
        logger.info("ontology.loaded base=%s generated=%s", base_dir, gen_dir)
        try:
            _load_delta_facets()
        except Exception:
            pass
        return runtime
    except FileNotFoundError as exc:
        logger.warning("ontology.files_missing %s", exc)
        return None


def _resolve_base_dir(explicit: Optional[str]) -> Optional[Path]:
    here = Path(__file__).resolve()
    search: list[Path] = []
    # 1) explicit path if provided
    if explicit:
        search.append(Path(explicit))
    # 2) prefer platform-specific ontology dir based on settings.default_platform
    try:
        from ..config import get_settings as _get_settings  # local import to avoid cycles
        _plat = (_get_settings().default_platform or "amazon").lower()
        search.append(Path("ontology") / _plat)
    except Exception:
        pass
    # 3) generic search up the tree
    for parent in here.parents:
        if explicit:
            search.append(parent / explicit)
        search.append(parent / "ontology")
    for candidate in search:
        if not candidate.exists():
            continue
        if candidate.is_file():
            candidate = candidate.parent
        if (candidate / "concepts.yml").exists():
            return candidate
        if candidate.is_dir():
            for child in candidate.iterdir():
                if child.is_dir() and (child / "concepts.yml").exists():
                    return child
    return None


def _resolve_generated_dir(explicit: Optional[str]) -> Optional[Path]:
    here = Path(__file__).resolve()
    targets: list[str] = []
    if explicit:
        targets.append(explicit)
    else:
        # Prefer platform-specific generated dir if configured
        try:
            from ..config import get_settings as _get_settings  # local import to avoid cycles
            _plat = (_get_settings().default_platform or "amazon").lower()
            targets.append(f"generated/{_plat}")
        except Exception:
            pass
        # Fall back to amazon then generic generated root
        targets.append("generated/amazon")
        targets.append("generated")
    search: list[Path] = []
    for target in targets:
        search.append(Path(target))
        for parent in here.parents:
            search.append(parent / target)
            if "/" in target:
                search.append(parent / target.split("/")[0])
    for candidate in search:
        if not candidate.exists():
            continue
        if (candidate / "categories.yml").exists():
            return candidate
        if candidate.is_dir():
            for child in candidate.iterdir():
                if child.is_dir() and (child / "categories.yml").exists():
                    return child
    return None


def _load_delta_facets(path: Optional[str] = None) -> None:
    global _DELTA_FACETS
    _DELTA_FACETS = set()
    # Default delta path
    here = Path(__file__).resolve()
    candidates: list[Path] = []
    if path:
        candidates.append(Path(path))
    for parent in here.parents:
        candidates.append(parent / "ontology" / "ontology_delta.yml")
    for p in candidates:
        try:
            if p.exists():
                data = p.read_text(encoding="utf-8")
                obj = yaml.safe_load(data)
                for cand in (obj.get("candidates") or []):
                    if (cand.get("status") == "promoted") and cand.get("facet"):
                        _DELTA_FACETS.add(str(cand.get("facet")).lower())
                break
        except Exception:
            continue


def _load_yaml(path: Path) -> Dict[str, object]:
    with path.open("r", encoding="utf-8") as handle:
        return yaml.safe_load(handle) or {}


def _try_load_yaml(path: Path) -> Dict[str, object]:
    try:
        if path.exists():
            return _load_yaml(path)
    except Exception:
        return {}
    return {}


def _load_ontology(base_dir: Path, generated_dir: Optional[Path]) -> OntologyRuntime:
    concepts_yaml = _load_yaml(base_dir / "concepts.yml")
    mapping_yaml = _load_yaml(base_dir / "mapping.yml") if (base_dir / "mapping.yml").exists() else {}
    # Optional synonyms.yml (additional concept aliases)
    synonyms_yaml = _try_load_yaml(base_dir / "synonyms.yml")

    concept_aliases: Dict[str, str] = {}
    concepts: Dict[str, ConceptConfig] = {}

    mapping_config = mapping_yaml.get("concept_mapping", {}) if isinstance(mapping_yaml, dict) else {}

    for name, cfg in (concepts_yaml.get("concepts") or {}).items():
        name = str(name)
        categories_ref = list(cfg.get("categories_ref", []) or [])
        include_keywords = list(cfg.get("include_keywords", []) or [])
        exclude_keywords = list(cfg.get("exclude_keywords", []) or [])
        # Merge synonyms: concepts.yml + synonyms.yml (concept level)
        extra_syns = []
        try:
            extra_syns = list((synonyms_yaml.get("synonyms", {}) or {}).get(name, []) or []) if isinstance(synonyms_yaml, dict) else []
        except Exception:
            extra_syns = []
        synonyms = list(cfg.get("synonyms", []) or []) + extra_syns + [name]
        mapping_entry = mapping_config.get(name, {}) if isinstance(mapping_config, dict) else {}
        generated_refs = list(mapping_entry.get("generated_categories", []) or [])
        include_keywords.extend(mapping_entry.get("include_keywords", []) or [])
        exclude_keywords.extend(mapping_entry.get("exclude_keywords", []) or [])
        concepts[name] = ConceptConfig(
            name=name,
            categories_ref=categories_ref,
            include_keywords=include_keywords,
            exclude_keywords=exclude_keywords,
            generated_refs=generated_refs,
        )
        for alias in synonyms:
            concept_aliases[str(alias).lower()] = name

    relations: Dict[str, str] = {}
    for key, cfg in (concepts_yaml.get("relations") or {}).items():
        synonyms = list(cfg.get("synonyms", []) or []) + [key]
        for alias in synonyms:
            relations[str(alias).lower()] = key

    occasions: Dict[str, str] = {}
    occasion_rules: Dict[str, OccasionConfig] = {}
    for key, cfg in (concepts_yaml.get("occasions") or {}).items():
        synonyms = list(cfg.get("synonyms", []) or []) + [key]
        for alias in synonyms:
            occasions[str(alias).lower()] = key
        occasion_rules[key] = OccasionConfig(
            name=key,
            prefer_keywords=list(cfg.get("prefer", []) or []),
            boost_categories=list(cfg.get("categories", []) or []),
        )

    personas: Dict[str, PersonaConfig] = {}
    for key, cfg in (concepts_yaml.get("personas") or {}).items():
        rules = cfg.get("rules", {}) if isinstance(cfg, dict) else {}
        prefer = list(rules.get("prefer", []) or [])
        avoid = list(rules.get("avoid", []) or [])
        max_weight = rules.get("max_weight_kg")
        personas[key] = PersonaConfig(
            name=key,
            prefer=prefer,
            avoid=avoid,
            max_weight_kg=float(max_weight) if max_weight is not None else None,
        )

    generated: Dict[str, GeneratedCategory] = {}
    if generated_dir:
        categories_file = generated_dir / "categories.yml"
        keywords_file = generated_dir / "keywords_by_category.yml"
        attributes_file = generated_dir / "attribute_hints.yml"
        categories_data = _load_yaml(categories_file) if categories_file.exists() else {}
        keywords_data = _load_yaml(keywords_file) if keywords_file.exists() else {}
        attributes_data = _load_yaml(attributes_file) if attributes_file.exists() else {}
        keyword_map = keywords_data.get("keywords", {}) if isinstance(keywords_data, dict) else {}
        attribute_map = attributes_data.get("attributes", {}) if isinstance(attributes_data, dict) else {}
        for name, cfg in (categories_data.get("categories") or {}).items():
            browse_nodes = [int(bn) for bn in cfg.get("browse_nodes", []) or []]
            generated[name] = GeneratedCategory(
                name=name,
                browse_nodes=browse_nodes,
                include_keywords=list((keyword_map.get(name) or {}).get("include", []) or []),
                exclude_keywords=list((keyword_map.get(name) or {}).get("exclude", []) or []),
                attributes_prefer=list((attribute_map.get(name) or {}).get("prefer", []) or []),
                attributes_avoid=list((attribute_map.get(name) or {}).get("avoid", []) or []),
            )

    return OntologyRuntime(
        concepts=concepts,
        concept_aliases=concept_aliases,
        relations=relations,
        occasions=occasions,
        personas=personas,
        occasion_rules=occasion_rules,
        generated=generated,
    )


def map_slots_to_amazon(slots: SlotResponse, ontology: Optional[OntologyRuntime] = None) -> Dict[str, object]:
    ont = ontology or default_ontology()
    return ont.map_slots_to_amazon(slots)


def _resolve_platform_dir(platform: str) -> Path:
    settings = get_settings()
    configured = Path(settings.ontology_dir)
    platform = platform.lower()
    candidates: list[Path] = []
    if configured.name.lower() == platform:
        candidates.append(configured)
    else:
        candidates.append(configured.parent / platform)
    candidates.append(Path("ontology") / platform)
    candidates.append(configured)
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate.exists() and candidate.name.lower().endswith(platform):
            return candidate
    for candidate in candidates:
        candidate = candidate.resolve()
        if candidate.exists():
            return candidate
    return (Path("ontology") / platform).resolve()


def load_concepts(platform: str) -> Dict[str, object]:
    base_dir = _resolve_platform_dir(platform)
    concepts_file = base_dir / "concepts.yml"
    if not concepts_file.exists():
        return {}
    return _load_yaml(concepts_file)


def _load_mapping(platform: str) -> Dict[str, object]:
    base_dir = _resolve_platform_dir(platform)
    mapping_file = base_dir / "mapping.yml"
    if not mapping_file.exists():
        return {}
    return _load_yaml(mapping_file)


def _load_platform_synonyms(platform: str) -> dict[str, list[str]]:
    """Load platform-level synonyms.yml if present.

    Returns mapping of concept_key -> list[alias]
    """
    key = platform.lower()
    if key in _PLATFORM_SYNONYMS:
        return _PLATFORM_SYNONYMS[key]
    base = _resolve_platform_dir(platform)
    data = _try_load_yaml(base / "synonyms.yml")
    syns = {}
    try:
        syns = dict((data.get("synonyms") or {})) if isinstance(data, dict) else {}
    except Exception:
        syns = {}
    _PLATFORM_SYNONYMS[key] = syns
    return syns


def _load_platform_prune(platform: str) -> dict[str, object]:
    """Load platform-level prune.yml if present.

    Structure example:
    prune:
      concepts: ["foo"]
      category_ids: ["123", "Kindle"]
      keywords: ["ebook", "repair"]
    """
    key = platform.lower()
    if key in _PLATFORM_PRUNE:
        return _PLATFORM_PRUNE[key]
    base = _resolve_platform_dir(platform)
    data = _try_load_yaml(base / "prune.yml")
    cfg = {}
    try:
        cfg = dict((data.get("prune") or {})) if isinstance(data, dict) else {}
    except Exception:
        cfg = {}
    _PLATFORM_PRUNE[key] = cfg
    return cfg


def map_slots_to_queries(slots: SlotResponse, platform: str, raw_query: str | None = None) -> Dict[str, object]:
    platform = (platform or "amazon").lower()
    if platform == "amazon":
        mapped = map_slots_to_amazon(slots)
        browse_nodes = mapped.get("browse_nodes") or []
        # Apply optional prune rules for Amazon (browse nodes / keywords)
        prune = _load_platform_prune("amazon")
        if prune:
            bn_pruned = set(str(x) for x in (prune.get("category_ids") or []))
            if bn_pruned:
                browse_nodes = [bn for bn in browse_nodes if str(bn) not in bn_pruned]
                mapped["browse_nodes"] = browse_nodes
            kw_pruned = list(prune.get("keywords", []) or [])
            if kw_pruned:
                exc = list(mapped.get("keywords_exc", []) or [])
                for k in kw_pruned:
                    if k not in exc:
                        exc.append(k)
                mapped["keywords_exc"] = exc
        return {
            "platform": "amazon",
            "concepts": mapped.get("concepts", []),
            "keywords_inc": mapped.get("keywords_inc", []),
            "keywords_exc": mapped.get("keywords_exc", []),
            "category_ids": browse_nodes,
            "policy": mapped.get("policy", {}),
        }

    data = load_concepts(platform)
    mapping_data = _load_mapping(platform)
    concepts_cfg = data.get("concepts", {}) if isinstance(data, dict) else {}
    persona_cfgs = data.get("personas", {}) if isinstance(data, dict) else {}
    occasion_cfgs = data.get("occasions", {}) if isinstance(data, dict) else {}
    category_map = mapping_data.get("categories", {}) if isinstance(mapping_data, dict) else {}

    def extend_unique(target: list[str], values: list[str] | None) -> None:
        for value in values or []:
            if value and value not in target:
                target.append(value)

    # Build concept synonyms from ontology + optional synonyms.yml
    extra_syns = _load_platform_synonyms(platform)
    concept_synonyms: Dict[str, Set[str]] = {}
    for concept_name, conf in concepts_cfg.items():
        aliases = set()
        aliases.add(slugify(concept_name))
        for alias in (conf.get("synonyms") or []):
            aliases.add(slugify(str(alias)))
        # Merge additional aliases if provided
        for alias in (extra_syns.get(concept_name) or []):
            aliases.add(slugify(str(alias)))
        concept_synonyms[concept_name] = {slug for slug in aliases if slug}

    selected: list[str] = []
    for interest in slots.interests:
        slug = slugify(interest)
        for concept_name, aliases in concept_synonyms.items():
            if slug in aliases:
                selected.append(concept_name)
                break
    selected = list(dict.fromkeys(selected))

    if not selected and raw_query:
        raw_lower = raw_query.lower()
        tokens = {slugify(token) for token in re.findall(r"[\w']+", raw_lower)}
        for concept_name, aliases in concept_synonyms.items():
            conf = concepts_cfg.get(concept_name, {}) or {}
            include_keywords = conf.get("include_keywords", []) or []
            if tokens.intersection(aliases):
                selected.append(concept_name)
                continue
            for keyword in include_keywords:
                if keyword and keyword.lower() in raw_lower:
                    selected.append(concept_name)
                    break
        selected = list(dict.fromkeys(selected))

    keywords_inc: list[str] = []
    keywords_exc: list[str] = []
    category_ids: list[str] = []

    for concept in selected:
        conf = concepts_cfg.get(concept, {}) or {}
        extend_unique(keywords_inc, list(conf.get("include_keywords", []) or []))
        extend_unique(keywords_exc, list(conf.get("exclude_keywords", []) or []))
        extend_unique(category_ids, list(category_map.get(concept, []) or []))

    # Apply platform prune rules (concepts/category_ids/keywords)
    prune = _load_platform_prune(platform)
    if prune:
        pruned_concepts = set(str(x) for x in (prune.get("concepts") or []))
        if pruned_concepts:
            selected = [c for c in selected if c not in pruned_concepts]
        pruned_ids = set(str(x) for x in (prune.get("category_ids") or []))
        if pruned_ids and category_ids:
            category_ids = [cid for cid in category_ids if str(cid) not in pruned_ids]
        pruned_keywords = list(prune.get("keywords", []) or [])
        if pruned_keywords:
            for k in pruned_keywords:
                if k not in keywords_exc:
                    keywords_exc.append(k)

    # Apply delta facets (promoted) if found in raw_query and platform allowed
    from ..config import get_settings
    allowed = set(get_settings().delta_facets_platforms or ["shopify"]) if platform else {"shopify"}
    if raw_query and _DELTA_FACETS and platform in allowed:
        rq = raw_query.lower()
        for facet in _DELTA_FACETS:
            if facet in rq:
                extend_unique(keywords_inc, [facet])

    persona_key = None
    persona_policy: dict[str, object] | None = None
    for constraint in slots.constraints:
        slug = slugify(constraint)
        if slug in persona_cfgs:
            persona_key = slug
            rules = persona_cfgs[slug].get("rules", {}) if isinstance(persona_cfgs[slug], dict) else {}
            persona_policy = dict(rules)
            extend_unique(keywords_inc, list(rules.get("prefer", []) or []))
            extend_unique(keywords_exc, list(rules.get("avoid", []) or []))
            break

    occ_policy: dict[str, object] | None = None
    if slots.occasion:
        occ_slug = slugify(slots.occasion)
        if occ_slug in occasion_cfgs:
            occ_conf = occasion_cfgs[occ_slug]
            if isinstance(occ_conf, dict):
                prefer = list(occ_conf.get("prefer", []) or [])
                extend_unique(keywords_inc, prefer)
                occ_policy = {"prefer": prefer}

    return {
        "platform": platform,
        "concepts": selected,
        "keywords_inc": keywords_inc,
        "keywords_exc": keywords_exc,
        "category_ids": category_ids,
        "policy": {
            "persona": persona_policy,
            "persona_key": persona_key,
            "occasion": occ_policy,
        },
    }



__all__ = [
    "default_ontology",
    "detect_interests",
    "detect_recipient",
    "detect_occasion",
    "map_slots_to_amazon",
    "map_slots_to_queries",
    "load_concepts",
    "warmup_ontology",
]
