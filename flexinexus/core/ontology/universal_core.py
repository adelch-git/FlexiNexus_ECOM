"""
Universal Core Ontology - Foundation for ALL domains.

This module defines the Core Universal concepts that can be extracted from
ANY API, regardless of domain (e-commerce, finance, social, support, etc.).

The Core Universal provides:
1. Baseline concepts (Party, Asset, Event, etc.)
2. Generic field patterns (id, name, timestamp, amount, status)
3. Zero-concept guardrail (GUARANTEES minimum extraction)
4. Domain-agnostic extraction logic

Philosophy:
- Maximum genericity (works for 100% of APIs)
- Minimal assumptions (no domain-specific semantics)
- Reliable baseline (never returns 0 concepts)
- Extensible foundation (Domain Packs build on top)

Architecture:
    API Samples → Pattern Detection → Core Concepts → Baseline Ontology
    
    Then Domain Packs can enhance/specialize these core concepts.
"""

from __future__ import annotations

import logging
import re
from collections import defaultdict
from dataclasses import dataclass, field as dc_field
from enum import Enum
from typing import Any, Dict, List, Optional, Set, Tuple

from pydantic import BaseModel, Field

logger = logging.getLogger(__name__)


# ============================================================================
# CORE UNIVERSAL SEMANTICS (Domain-agnostic)
# ============================================================================

class CoreSemantic(str, Enum):
    """
    Core semantic types applicable to ANY API domain.
    
    These are universal patterns found across all APIs:
    - Identifiers (id, key, reference)
    - Names (title, name, label)
    - Descriptions (text, description, notes)
    - Amounts (value, amount, quantity, count)
    - Temporal (timestamps, dates, periods)
    - Status (state, status, condition)
    - Relations (links, references, associations)
    """
    
    # Identifiers (100% universal)
    ID = "id"
    KEY = "key"
    REFERENCE = "reference"
    
    # Names & Labels (99% universal)
    NAME = "name"
    TITLE = "title"
    LABEL = "label"
    
    # Descriptions (95% universal)
    DESCRIPTION = "description"
    TEXT = "text"
    NOTES = "notes"
    
    # Amounts & Values (90% universal - finance, commerce, metrics)
    AMOUNT = "amount"
    VALUE = "value"
    QUANTITY = "quantity"
    COUNT = "count"
    
    # Monetary (80% universal - finance, commerce, billing)
    CURRENCY = "currency"
    UNIT = "unit"
    
    # Temporal (99% universal)
    TIMESTAMP = "timestamp"
    CREATED = "created"
    UPDATED = "updated"
    DATE = "date"
    
    # Status & State (95% universal)
    STATUS = "status"
    STATE = "state"
    CONDITION = "condition"
    
    # Actors & Parties (90% universal)
    USER = "user"
    OWNER = "owner"
    ACTOR = "actor"
    
    # Relations (85% universal)
    LINK = "link"
    URL = "url"
    RELATION = "relation"
    
    # Types (90% universal)
    TYPE = "type"
    KIND = "kind"
    CATEGORY = "category"  # Generic classification
    
    # Metadata (85% universal)
    METADATA = "metadata"
    PROPERTIES = "properties"
    ATTRIBUTES = "attributes"
    
    # Unknown (fallback)
    UNKNOWN = "unknown"


# ============================================================================
# CORE UNIVERSAL ENTITIES (8 baseline concepts)
# ============================================================================

@dataclass
class CoreEntity:
    """Base class for Core Universal entities."""
    
    name: str
    description: str
    aliases: List[str]
    required_patterns: List[str]  # At least one must match
    optional_patterns: List[str]  # Enhance confidence if present
    confidence_base: float = 0.6   # Base confidence if matched


# Core Universal Entities (applicable to ANY domain)
CORE_ENTITIES = {
    "Party": CoreEntity(
        name="Party",
        description="Entity that acts or owns (person, organization, user, customer, actor)",
        aliases=["Person", "Organization", "User", "Customer", "Actor", "Agent", "Member"],
        required_patterns=[
            # Identifiers + human attributes
            r"(user|customer|person|actor|member|owner|creator|author)_?(id|name|email)",
            r"(id|key|reference).*(user|customer|person|member)",
            r"(email|username|phone|contact)",
            r"(first|last)_?name",
        ],
        optional_patterns=[
            r"(address|location|country|city)",
            r"(organization|company|account)",
            r"(role|permission|access)",
        ],
        confidence_base=0.7,
    ),
    
    "Asset": CoreEntity(
        name="Asset",
        description="Thing owned, exchanged, or managed (item, resource, product, document, entity)",
        aliases=["Item", "Resource", "Product", "Entity", "Object", "Thing"],
        required_patterns=[
            # Generic thing identifiers
            r"(item|product|resource|entity|object|thing)_?(id|name|title)",
            r"(id|key|reference).*(item|product|resource|entity)",
            r"(title|name|label)",
            r"(description|summary|text)",
        ],
        optional_patterns=[
            r"(type|kind|category)",
            r"(owner|creator|author)",
            r"(image|media|attachment)",
            r"(properties|attributes|metadata)",
        ],
        confidence_base=0.7,
    ),
    
    "Event": CoreEntity(
        name="Event",
        description="Something that happens or happened (action, transaction, activity, operation)",
        aliases=["Action", "Transaction", "Activity", "Operation", "Process", "Task"],
        required_patterns=[
            # Temporal + action indicators
            r"(created|updated|modified|deleted|executed|processed)_?(at|date|time)",
            r"(timestamp|date|time|datetime)",
            r"(event|action|activity|transaction|operation)_?(id|type|name)",
            r"(status|state|condition)",
        ],
        optional_patterns=[
            r"(actor|user|initiator|performer)",
            r"(object|target|subject|entity)",
            r"(result|outcome|response)",
            r"(reason|description|message)",
        ],
        confidence_base=0.8,  # Strong pattern
    ),
    
    "MonetaryAmount": CoreEntity(
        name="MonetaryAmount",
        description="Financial value or quantity (price, amount, fee, cost, balance)",
        aliases=["Value", "Price", "Amount", "Fee", "Cost", "Balance", "Total"],
        required_patterns=[
            # Money patterns
            r"(price|amount|cost|fee|balance|total|value|charge)",
            r"(currency|unit)",
            r"amount.*(currency|unit)",
            r"(value|quantity).*(currency|unit)",
        ],
        optional_patterns=[
            r"(discount|tax|shipping)",
            r"(minimum|maximum|estimated)",
            r"(gross|net|subtotal)",
        ],
        confidence_base=0.8,  # Strong pattern
    ),
    
    "Instrument": CoreEntity(
        name="Instrument",
        description="Means to perform action (payment method, token, credential, key, tool)",
        aliases=["PaymentMethod", "Token", "Credential", "Key", "Tool", "Method"],
        required_patterns=[
            # Instrument identifiers
            r"(payment|card|method|token|credential|key|auth)_?(id|type|name)",
            r"(instrument|tool|means)_?(id|type)",
            r"(api|access|auth)_?(key|token|credential)",
        ],
        optional_patterns=[
            r"(holder|owner|user)",
            r"(status|state|active|valid)",
            r"(expires|expiry|expiration)",
            r"(type|brand|issuer)",
        ],
        confidence_base=0.7,
    ),
    
    "Document": CoreEntity(
        name="Document",
        description="Formal record or proof (invoice, receipt, report, certificate, record)",
        aliases=["Invoice", "Receipt", "Record", "Report", "Certificate", "Statement"],
        required_patterns=[
            # Document patterns
            r"(invoice|receipt|document|record|report|statement|certificate)_?(id|number|date)",
            r"(number|reference).*(invoice|receipt|document)",
            r"(date|issued|created).*(document|invoice|receipt)",
        ],
        optional_patterns=[
            r"(total|amount|value|sum)",
            r"(items|lines|entries)",
            r"(customer|client|party)",
            r"(status|state|paid|pending)",
        ],
        confidence_base=0.7,
    ),
    
    "State": CoreEntity(
        name="State",
        description="Status or condition at a point in time (status, stage, phase, condition)",
        aliases=["Status", "Condition", "Stage", "Phase", "Step"],
        required_patterns=[
            # Status patterns
            r"(status|state|condition|stage|phase)",
            r"(active|inactive|pending|completed|failed|success)",
            r"(enabled|disabled|available|unavailable)",
        ],
        optional_patterns=[
            r"(reason|message|description)",
            r"(timestamp|date|time|when)",
            r"(changed|updated|transitioned)",
        ],
        confidence_base=0.6,  # Common pattern
    ),
    
    "Relation": CoreEntity(
        name="Relation",
        description="Link or association between entities (reference, link, connection)",
        aliases=["Link", "Reference", "Association", "Connection", "Membership"],
        required_patterns=[
            # Relation patterns
            r"(relation|link|reference|association|connection)_?(id|type)",
            r"(from|to|source|target|parent|child)_?(id|ref)",
            r".*_id$",  # Foreign key pattern
            r".*_ref$",  # Reference pattern
        ],
        optional_patterns=[
            r"(type|kind|role)",
            r"(properties|attributes|metadata)",
            r"(created|established|since)",
        ],
        confidence_base=0.5,  # Lower confidence (very generic)
    ),
}


# ============================================================================
# CORE UNIVERSAL PATTERNS (Field detection)
# ============================================================================

CORE_FIELD_PATTERNS = {
    # Identifiers (highest priority)
    CoreSemantic.ID: [
        r"^id$",
        r"^.*_id$",
        r"^.*Id$",
        r"^key$",
        r"^.*_key$",
        r"^.*Key$",
    ],
    
    # Names & Titles
    CoreSemantic.NAME: [
        r"^name$",
        r"^.*_name$",
        r"^.*Name$",
        r"^display_?name$",
        r"^full_?name$",
    ],
    
    CoreSemantic.TITLE: [
        r"^title$",
        r"^.*_title$",
        r"^.*Title$",
        r"^heading$",
    ],
    
    CoreSemantic.LABEL: [
        r"^label$",
        r"^.*_label$",
        r"^.*Label$",
    ],
    
    # Descriptions
    CoreSemantic.DESCRIPTION: [
        r"^description$",
        r"^.*_description$",
        r"^.*Description$",
        r"^desc$",
    ],
    
    CoreSemantic.TEXT: [
        r"^text$",
        r"^content$",
        r"^body$",
        r"^message$",
    ],
    
    CoreSemantic.NOTES: [
        r"^notes?$",
        r"^comments?$",
        r"^memo$",
    ],
    
    # Amounts & Values
    CoreSemantic.AMOUNT: [
        r"^amount$",
        r"^.*_amount$",
        r"^.*Amount$",
        r"^total$",
        r"^sum$",
    ],
    
    CoreSemantic.VALUE: [
        r"^value$",
        r"^.*_value$",
        r"^.*Value$",
    ],
    
    CoreSemantic.QUANTITY: [
        r"^quantity$",
        r"^qty$",
        r"^count$",
        r"^number$",
    ],
    
    CoreSemantic.COUNT: [
        r"^count$",
        r"^.*_count$",
        r"^.*Count$",
    ],
    
    # Monetary
    CoreSemantic.CURRENCY: [
        r"^currency$",
        r"^.*_currency$",
        r"^.*Currency$",
    ],
    
    CoreSemantic.UNIT: [
        r"^unit$",
        r"^.*_unit$",
        r"^.*Unit$",
    ],
    
    # Temporal
    CoreSemantic.TIMESTAMP: [
        r"^timestamp$",
        r"^.*_timestamp$",
        r"^.*Timestamp$",
        r"^ts$",
    ],
    
    CoreSemantic.CREATED: [
        r"^created(_?at)?$",
        r"^create_?time$",
        r"^creation_?date$",
        r"^.*Created$",
    ],
    
    CoreSemantic.UPDATED: [
        r"^updated(_?at)?$",
        r"^update_?time$",
        r"^last_?modified$",
        r"^.*Updated$",
        r"^.*Modified$",
    ],
    
    CoreSemantic.DATE: [
        r"^date$",
        r"^.*_date$",
        r"^.*Date$",
    ],
    
    # Status & State
    CoreSemantic.STATUS: [
        r"^status$",
        r"^.*_status$",
        r"^.*Status$",
    ],
    
    CoreSemantic.STATE: [
        r"^state$",
        r"^.*_state$",
        r"^.*State$",
    ],
    
    CoreSemantic.CONDITION: [
        r"^condition$",
        r"^.*_condition$",
        r"^.*Condition$",
    ],
    
    # Actors
    CoreSemantic.USER: [
        r"^user(_?id)?$",
        r"^.*_user$",
        r"^.*User$",
    ],
    
    CoreSemantic.OWNER: [
        r"^owner(_?id)?$",
        r"^.*_owner$",
        r"^.*Owner$",
    ],
    
    CoreSemantic.ACTOR: [
        r"^actor(_?id)?$",
        r"^.*_actor$",
        r"^.*Actor$",
        r"^performer$",
    ],
    
    # Relations
    CoreSemantic.LINK: [
        r"^link$",
        r"^.*_link$",
        r"^.*Link$",
        r"^.*_ref$",
        r"^.*Ref$",
    ],
    
    CoreSemantic.URL: [
        r"^url$",
        r"^.*_url$",
        r"^.*Url$",
        r"^.*URL$",
        r"^href$",
    ],
    
    # Types
    CoreSemantic.TYPE: [
        r"^type$",
        r"^.*_type$",
        r"^.*Type$",
    ],
    
    CoreSemantic.KIND: [
        r"^kind$",
        r"^.*_kind$",
        r"^.*Kind$",
    ],
    
    CoreSemantic.CATEGORY: [
        r"^category$",
        r"^.*_category$",
        r"^.*Category$",
    ],
    
    # Metadata
    CoreSemantic.METADATA: [
        r"^metadata$",
        r"^meta$",
        r"^.*_metadata$",
    ],
    
    CoreSemantic.PROPERTIES: [
        r"^properties$",
        r"^props$",
        r"^.*_properties$",
    ],
    
    CoreSemantic.ATTRIBUTES: [
        r"^attributes$",
        r"^attrs$",
        r"^.*_attributes$",
    ],
}


# ============================================================================
# CORE UNIVERSAL EXTRACTOR
# ============================================================================

@dataclass
class CoreExtractionResult:
    """Result of Core Universal extraction."""
    
    concepts: List[Dict[str, Any]]
    """Extracted core concepts"""
    
    confidence: float
    """Overall confidence (0.0-1.0)"""
    
    field_mappings: Dict[str, str]
    """Field name → semantic type"""
    
    entity_evidence: Dict[str, List[str]]
    """Entity → matched patterns"""
    
    total_fields: int
    """Total fields analyzed"""
    
    matched_fields: int
    """Fields successfully mapped"""


class UniversalCoreExtractor:
    """
    Universal Core Extractor - Works with ANY API.
    
    Extracts baseline concepts from API samples using domain-agnostic patterns.
    Guarantees non-zero extraction (Zero-Concept Guardrail).
    """
    
    def __init__(self):
        self.entities = CORE_ENTITIES
        self.patterns = CORE_FIELD_PATTERNS
    
    def extract_from_samples(
        self,
        samples: List[Dict[str, Any]],
        entity_name: Optional[str] = None,
    ) -> CoreExtractionResult:
        """
        Extract Core Universal concepts from API samples.
        
        Args:
            samples: List of sample objects from API
            entity_name: Optional entity name hint
            
        Returns:
            CoreExtractionResult with guaranteed concepts
        """
        if not samples:
            logger.warning("No samples provided, returning minimal core")
            return self._minimal_extraction()
        
        # Collect all fields from samples
        all_fields = self._collect_fields(samples)
        logger.info(f"Core extraction: {len(all_fields)} unique fields found")
        
        # Detect field semantics
        field_mappings = self._detect_field_semantics(all_fields)
        logger.info(f"Core extraction: {len(field_mappings)} fields mapped")
        
        # Detect entities based on field patterns
        entity_evidence = self._detect_entities(all_fields)
        logger.info(f"Core extraction: {len(entity_evidence)} entities detected")
        
        # Generate concepts
        concepts = self._generate_concepts(entity_name, field_mappings, entity_evidence)
        logger.info(f"Core extraction: {len(concepts)} concepts generated")
        
        # Calculate confidence
        confidence = self._calculate_confidence(
            len(all_fields),
            len(field_mappings),
            len(entity_evidence),
        )
        
        result = CoreExtractionResult(
            concepts=concepts,
            confidence=confidence,
            field_mappings=field_mappings,
            entity_evidence=entity_evidence,
            total_fields=len(all_fields),
            matched_fields=len(field_mappings),
        )
        
        # Zero-Concept Guardrail
        if not result.concepts:
            logger.warning("Zero concepts detected, applying guardrail")
            result = self._apply_guardrail(all_fields, entity_name)
        
        return result
    
    def _collect_fields(self, samples: List[Dict[str, Any]]) -> Set[str]:
        """Collect all unique field names from samples."""
        fields = set()
        
        for sample in samples:
            if isinstance(sample, dict):
                fields.update(self._flatten_keys(sample))
        
        return fields
    
    def _flatten_keys(self, obj: Dict[str, Any], prefix: str = "") -> Set[str]:
        """Flatten nested dict keys."""
        keys = set()
        
        for key, value in obj.items():
            full_key = f"{prefix}.{key}" if prefix else key
            keys.add(full_key)
            
            # Recurse into nested objects (1 level only)
            if isinstance(value, dict):
                keys.update(self._flatten_keys(value, full_key))
            elif isinstance(value, list) and value and isinstance(value[0], dict):
                keys.update(self._flatten_keys(value[0], f"{full_key}[]"))
        
        return keys
    
    def _detect_field_semantics(self, fields: Set[str]) -> Dict[str, str]:
        """Map fields to semantic types."""
        mappings = {}
        
        for field in fields:
            semantic = self._classify_field(field)
            if semantic != CoreSemantic.UNKNOWN:
                mappings[field] = semantic.value
        
        return mappings
    
    def _classify_field(self, field_name: str) -> CoreSemantic:
        """Classify a single field to semantic type."""
        # Normalize field name (last segment after dot)
        normalized = field_name.split(".")[-1].split("[]")[-1]
        
        # Try patterns
        for semantic, patterns in self.patterns.items():
            for pattern in patterns:
                if re.match(pattern, normalized, re.IGNORECASE):
                    return semantic
        
        return CoreSemantic.UNKNOWN
    
    def _detect_entities(self, fields: Set[str]) -> Dict[str, List[str]]:
        """Detect Core Universal entities from field patterns."""
        entity_evidence = defaultdict(list)
        
        all_fields_str = " ".join(fields).lower()
        
        for entity_name, entity in self.entities.items():
            # Check required patterns
            for pattern in entity.required_patterns:
                if re.search(pattern, all_fields_str, re.IGNORECASE):
                    entity_evidence[entity_name].append(pattern)
            
            # Check optional patterns (bonus)
            for pattern in entity.optional_patterns:
                if re.search(pattern, all_fields_str, re.IGNORECASE):
                    entity_evidence[entity_name].append(f"optional:{pattern}")
        
        # Keep only entities with evidence
        return {k: v for k, v in entity_evidence.items() if v}
    
    def _generate_concepts(
        self,
        entity_name: Optional[str],
        field_mappings: Dict[str, str],
        entity_evidence: Dict[str, List[str]],
    ) -> List[Dict[str, Any]]:
        """Generate ontology concepts from detection results."""
        concepts = []
        
        # Entity hint from schema
        if entity_name:
            concept = {
                "name": entity_name,
                "type": "entity",
                "source": "schema_hint",
                "confidence": 0.8,
                "fields": list(field_mappings.keys()),
            }
            concepts.append(concept)
        
        # Detected entities
        for entity_name, evidence in entity_evidence.items():
            entity_def = self.entities[entity_name]
            
            # Calculate confidence based on evidence
            required_matches = sum(1 for e in evidence if not e.startswith("optional:"))
            optional_matches = sum(1 for e in evidence if e.startswith("optional:"))
            
            confidence = entity_def.confidence_base
            if required_matches >= 2:
                confidence += 0.1
            if optional_matches >= 1:
                confidence += 0.05
            
            confidence = min(confidence, 1.0)
            
            concept = {
                "name": entity_def.name,
                "type": "core_entity",
                "aliases": entity_def.aliases,
                "description": entity_def.description,
                "confidence": confidence,
                "evidence": evidence,
                "matched_patterns": len(evidence),
            }
            concepts.append(concept)
        
        return concepts
    
    def _calculate_confidence(
        self,
        total_fields: int,
        mapped_fields: int,
        detected_entities: int,
    ) -> float:
        """Calculate overall extraction confidence."""
        if total_fields == 0:
            return 0.0
        
        # Field coverage (40%)
        field_coverage = mapped_fields / total_fields
        
        # Entity detection (60%)
        entity_score = min(detected_entities / 3.0, 1.0)  # 3+ entities = perfect
        
        confidence = (field_coverage * 0.4) + (entity_score * 0.6)
        
        return round(confidence, 2)
    
    def _minimal_extraction(self) -> CoreExtractionResult:
        """Minimal extraction when no samples provided."""
        return CoreExtractionResult(
            concepts=[{
                "name": "GenericEntity",
                "type": "core_entity",
                "description": "Generic API entity (no samples provided)",
                "confidence": 0.3,
            }],
            confidence=0.3,
            field_mappings={},
            entity_evidence={},
            total_fields=0,
            matched_fields=0,
        )
    
    def _apply_guardrail(
        self,
        fields: Set[str],
        entity_name: Optional[str],
    ) -> CoreExtractionResult:
        """
        Zero-Concept Guardrail - GUARANTEE minimum extraction.
        
        This is critical: we NEVER return 0 concepts.
        """
        logger.warning("Applying Zero-Concept Guardrail")
        
        # Detect at least basic semantics
        has_id = any("id" in f.lower() for f in fields)
        has_name = any(("name" in f.lower() or "title" in f.lower()) for f in fields)
        has_timestamp = any(("created" in f.lower() or "date" in f.lower() or "time" in f.lower()) for f in fields)
        has_amount = any(("amount" in f.lower() or "value" in f.lower() or "price" in f.lower()) for f in fields)
        
        # Generate baseline concepts
        concepts = []
        
        if has_id or has_name:
            concepts.append({
                "name": entity_name or "Entity",
                "type": "core_entity",
                "description": "Generic entity detected from basic fields",
                "confidence": 0.5,
                "evidence": ["id or name field present"],
            })
        
        if has_timestamp:
            concepts.append({
                "name": "Event",
                "type": "core_entity",
                "description": "Temporal event detected from timestamp fields",
                "confidence": 0.6,
                "evidence": ["timestamp field present"],
            })
        
        if has_amount:
            concepts.append({
                "name": "MonetaryAmount",
                "type": "core_entity",
                "description": "Monetary value detected from amount fields",
                "confidence": 0.6,
                "evidence": ["amount/value field present"],
            })
        
        # Absolute minimum: Generic Asset
        if not concepts:
            concepts.append({
                "name": "Asset",
                "type": "core_entity",
                "description": "Generic asset (baseline guardrail)",
                "confidence": 0.4,
                "evidence": ["guardrail applied"],
            })
        
        logger.info(f"Guardrail generated {len(concepts)} concepts")
        
        return CoreExtractionResult(
            concepts=concepts,
            confidence=0.5,
            field_mappings={},
            entity_evidence={},
            total_fields=len(fields),
            matched_fields=0,
        )


# ============================================================================
# CONVENIENCE API
# ============================================================================

def extract_core_universal(
    samples: List[Dict[str, Any]],
    entity_name: Optional[str] = None,
) -> CoreExtractionResult:
    """
    Extract Core Universal concepts from API samples.
    
    This is the main entry point for Core Universal extraction.
    
    Args:
        samples: List of sample objects from API
        entity_name: Optional entity name hint from schema
        
    Returns:
        CoreExtractionResult with guaranteed concepts (Zero-Concept Guardrail)
    """
    extractor = UniversalCoreExtractor()
    return extractor.extract_from_samples(samples, entity_name)
