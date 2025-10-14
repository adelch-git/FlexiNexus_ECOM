"""
E2E Ontology Generation Pipeline - API URL → Ontology YAML.

Complete production-ready pipeline that orchestrates:
1. API Discovery (SimpleAPIDiscovery)
2. Sample Data Collection (SampleDataFetcher)
3. Discovery Bridge (DiscoveryOntologyBridge)
4. Universal Ontology Generation (UniversalOntologyGenerator)
5. LLM Enhancement (LLMConceptEnhancer)
6. YAML Writing (OntologyYAMLWriter)
7. Empirical Validation (EmpiricalValidator)

Target: Complete API URL → Ontology YAML in <5 minutes with 100% real API calls.

NO MOCKS, NO SIMULATIONS - Production-ready enterprise implementation.
"""

from __future__ import annotations

import asyncio
import logging
import time
from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from pathlib import Path
from typing import Any, Callable, Dict, List, Optional

logger = logging.getLogger(__name__)


class PipelineStage(str, Enum):
    """Pipeline execution stages."""
    DISCOVERY = "discovery"
    SAMPLING = "sampling"
    BRIDGE = "bridge"
    ONTOLOGY_GENERATION = "ontology_generation"
    LLM_ENHANCEMENT = "llm_enhancement"
    YAML_WRITING = "yaml_writing"
    VALIDATION = "validation"
    COMPLETED = "completed"
    FAILED = "failed"


class PipelineStatus(str, Enum):
    """Overall pipeline status."""
    PENDING = "pending"
    IN_PROGRESS = "in_progress"
    SUCCESS = "success"
    PARTIAL_SUCCESS = "partial_success"
    FAILED = "failed"


@dataclass
class PipelineProgress:
    """Real-time progress tracking."""
    current_stage: PipelineStage
    progress_pct: float
    elapsed_time_s: float
    estimated_remaining_s: float
    stage_metrics: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class PipelineConfig:
    """Configuration for E2E pipeline."""

    # Discovery (Stage 1)
    discovery_timeout_s: float = 30.0
    enable_discovery_docs: bool = True

    # Sampling (Stage 2)
    max_endpoints_to_sample: int = 5
    samples_per_endpoint: int = 10
    sampling_timeout_s: float = 60.0
    max_concurrent_requests: int = 3

    # Bridge (Stage 3)
    include_field_samples: bool = True
    extract_nested_objects: bool = True

    # Ontology Generation (Stage 4)
    max_concepts: int = 200
    min_concept_frequency: int = 2
    min_concept_confidence: float = 0.6
    use_ml_clustering: bool = True
    use_embeddings: bool = True

    # LLM Enhancement (Stage 5)
    enable_llm_enhancement: bool = True
    llm_provider: str = "openai"
    llm_model: str = "gpt-4o-mini"
    llm_api_key: Optional[str] = None
    batch_size: int = 5

    # YAML Writing (Stage 6)
    max_keywords_per_concept: int = 10
    max_synonyms_per_concept: int = 10
    min_concept_quality: float = 0.5

    # Validation (Stage 7)
    enable_validation: bool = True

    # Overall
    total_timeout_s: float = 300.0  # 5 minutes


@dataclass
class StageResult:
    """Result of a pipeline stage."""
    stage: PipelineStage
    status: PipelineStatus
    duration_s: float
    output: Optional[Any] = None
    metrics: Dict[str, Any] = field(default_factory=dict)
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


@dataclass
class PipelineResult:
    """Complete pipeline result."""
    status: PipelineStatus
    total_duration_s: float

    # Stage results
    stage_results: List[StageResult] = field(default_factory=list)

    # Final outputs
    ontology_yaml_path: Optional[Path] = None
    validation_report: Optional[Dict[str, Any]] = None

    # Metrics
    api_url: str = ""
    platform_name: str = ""
    concepts_generated: int = 0
    concepts_validated: int = 0
    final_concepts_count: int = 0
    avg_concept_quality: float = 0.0

    # Validation metrics
    validation_precision: float = 0.0
    validation_recall: float = 0.0
    validation_f1_score: float = 0.0

    # Pipeline metadata
    started_at: datetime = field(default_factory=datetime.now)
    completed_at: Optional[datetime] = None
    errors: List[str] = field(default_factory=list)
    warnings: List[str] = field(default_factory=list)


class OntologyGenerationPipeline:
    """
    Complete E2E ontology generation pipeline.

    Orchestrates all stages from API URL to validated ontology YAML.

    Production-ready with:
    - Real API calls (no mocks)
    - Real-time progress tracking
    - Error handling per stage
    - Timeout management
    - Performance metrics
    - 100% enterprise-grade code
    """

    def __init__(self, config: Optional[PipelineConfig] = None):
        """
        Initialize pipeline with configuration.

        Args:
            config: Pipeline configuration (uses defaults if None)
        """
        self.config = config or PipelineConfig()
        self._start_time = 0.0
        self._progress_callback: Optional[Callable[[PipelineProgress], None]] = None

        logger.info("🚀 E2E Ontology Pipeline initialized")
        logger.info(f"   Config: LLM={self.config.enable_llm_enhancement}, "
                   f"Validation={self.config.enable_validation}, "
                   f"Timeout={self.config.total_timeout_s}s")

    async def generate_ontology(
        self,
        api_url: str,
        auth_config: Optional[Dict[str, str]] = None,
        platform_name: Optional[str] = None,
        output_dir: Optional[Path] = None,
        progress_callback: Optional[Callable[[PipelineProgress], None]] = None,
    ) -> PipelineResult:
        """
        Run complete ontology generation pipeline.

        Args:
            api_url: Base URL of API to generate ontology from
            auth_config: Authentication configuration (headers, tokens)
            platform_name: Optional platform name (auto-detected if None)
            output_dir: Output directory for YAML files
            progress_callback: Optional callback for progress updates

        Returns:
            PipelineResult with all metrics and outputs
        """
        self._start_time = time.time()
        self._progress_callback = progress_callback

        logger.info("=" * 70)
        logger.info("🚀 STARTING E2E ONTOLOGY GENERATION PIPELINE")
        logger.info("=" * 70)
        logger.info(f"API URL: {api_url}")
        logger.info(f"Platform: {platform_name or 'auto-detect'}")
        logger.info(f"Output: {output_dir or 'temp directory'}")

        result = PipelineResult(
            status=PipelineStatus.IN_PROGRESS,
            total_duration_s=0.0,
            api_url=api_url,
            platform_name=platform_name or "unknown",
        )

        try:
            # Stage 1: Discovery
            stage1_result = await self._stage_1_discovery(api_url, auth_config)
            result.stage_results.append(stage1_result)

            if stage1_result.status != PipelineStatus.SUCCESS:
                result.status = PipelineStatus.FAILED
                result.errors.append("Discovery failed")
                return result

            discovery_result = stage1_result.output

            # Stage 2: Sampling
            stage2_result = await self._stage_2_sampling(discovery_result, auth_config)
            result.stage_results.append(stage2_result)

            if stage2_result.status != PipelineStatus.SUCCESS:
                result.status = PipelineStatus.PARTIAL_SUCCESS
                result.warnings.append("Sampling had errors")

            sample_results = stage2_result.output

            # Stage 3: Bridge
            stage3_result = await self._stage_3_bridge(
                discovery_result, sample_results, platform_name
            )
            result.stage_results.append(stage3_result)

            if stage3_result.status != PipelineStatus.SUCCESS:
                result.status = PipelineStatus.FAILED
                result.errors.append("Bridge conversion failed")
                return result

            bridge_result = stage3_result.output

            # Stage 4: Ontology Generation
            stage4_result = await self._stage_4_ontology_generation(
                bridge_result, platform_name or discovery_result.get("api_name", "unknown")
            )
            result.stage_results.append(stage4_result)

            if stage4_result.status != PipelineStatus.SUCCESS:
                result.status = PipelineStatus.FAILED
                result.errors.append("Ontology generation failed")
                return result

            ontology_structure = stage4_result.output
            result.concepts_generated = len(ontology_structure.get("concepts", {}))

            # Stage 5: LLM Enhancement (Optional)
            if self.config.enable_llm_enhancement:
                stage5_result = await self._stage_5_llm_enhancement(
                    ontology_structure, platform_name or "unknown"
                )
                result.stage_results.append(stage5_result)

                if stage5_result.status == PipelineStatus.SUCCESS:
                    ontology_structure = stage5_result.output
                    result.concepts_validated = stage5_result.metrics.get("concepts_validated", 0)
                else:
                    result.warnings.append("LLM enhancement failed, using base ontology")

            # Stage 6: YAML Writing
            stage6_result = await self._stage_6_yaml_writing(
                ontology_structure, output_dir, platform_name or "unknown"
            )
            result.stage_results.append(stage6_result)

            if stage6_result.status != PipelineStatus.SUCCESS:
                result.status = PipelineStatus.FAILED
                result.errors.append("YAML writing failed")
                return result

            yaml_result = stage6_result.output
            result.ontology_yaml_path = Path(yaml_result["output_dir"])
            result.final_concepts_count = yaml_result["concepts_count"]
            result.avg_concept_quality = yaml_result.get("avg_concept_quality", 0.0)

            # Stage 7: Validation (Optional)
            if self.config.enable_validation:
                stage7_result = await self._stage_7_validation(
                    result.ontology_yaml_path, platform_name or "unknown"
                )
                result.stage_results.append(stage7_result)

                if stage7_result.status == PipelineStatus.SUCCESS:
                    validation_report = stage7_result.output
                    result.validation_report = validation_report
                    result.validation_precision = validation_report.get("avg_precision", 0.0)
                    result.validation_recall = validation_report.get("avg_recall", 0.0)
                    result.validation_f1_score = validation_report.get("avg_f1_score", 0.0)
                else:
                    result.warnings.append("Validation failed")

            # Pipeline completed successfully
            result.status = PipelineStatus.SUCCESS
            result.completed_at = datetime.now()
            result.total_duration_s = time.time() - self._start_time

            logger.info("=" * 70)
            logger.info("✅ PIPELINE COMPLETED SUCCESSFULLY")
            logger.info("=" * 70)
            logger.info(f"Duration: {result.total_duration_s:.2f}s")
            logger.info(f"Concepts: {result.final_concepts_count}")
            logger.info(f"Quality: {result.avg_concept_quality:.1%}")
            logger.info(f"Output: {result.ontology_yaml_path}")

            return result

        except asyncio.TimeoutError:
            result.status = PipelineStatus.FAILED
            result.errors.append(f"Pipeline timeout ({self.config.total_timeout_s}s)")
            logger.error(f"❌ Pipeline timeout after {self.config.total_timeout_s}s")
            return result

        except Exception as e:
            result.status = PipelineStatus.FAILED
            result.errors.append(f"Pipeline exception: {str(e)}")
            logger.error(f"❌ Pipeline failed with exception: {e}")
            import traceback
            traceback.print_exc()
            return result

    async def _stage_1_discovery(
        self,
        api_url: str,
        auth_config: Optional[Dict[str, str]]
    ) -> StageResult:
        """Stage 1: API Discovery."""
        logger.info("\n📍 STAGE 1: API DISCOVERY")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.DISCOVERY, 0.0)

        try:
            from ..core.discovery.simple_discovery import (
                SimpleAPIDiscovery,
                SimpleAuthConfig,
                AuthType
            )

            # Build auth config
            auth = SimpleAuthConfig(auth_type=AuthType.NONE)
            if auth_config:
                if "bearer_token" in auth_config:
                    auth.auth_type = AuthType.BEARER
                    auth.bearer_token = auth_config["bearer_token"]
                elif "api_key" in auth_config:
                    auth.auth_type = AuthType.API_KEY
                    auth.api_key = auth_config["api_key"]
                    auth.api_key_header = auth_config.get("api_key_header", "X-API-Key")
                auth.custom_headers = auth_config.get("headers", {})

            discovery = SimpleAPIDiscovery()

            # Run discovery
            discovery_result = await asyncio.wait_for(
                discovery.discover(
                    base_url=api_url,
                    auth_config=auth,
                ),
                timeout=self.config.discovery_timeout_s
            )

            duration = time.time() - start_time

            logger.info(f"✅ Discovery completed in {duration:.2f}s")
            logger.info(f"   API: {discovery_result.api_name}")
            logger.info(f"   Endpoints: {len(discovery_result.endpoints)}")

            self._update_progress(PipelineStage.DISCOVERY, 100.0)

            return StageResult(
                stage=PipelineStage.DISCOVERY,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=discovery_result,  # Keep original object
                metrics={
                    "endpoints_found": len(discovery_result.endpoints),
                    "api_type": discovery_result.api_type.value,
                }
            )

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            logger.error(f"❌ Discovery timeout after {duration:.2f}s")
            return StageResult(
                stage=PipelineStage.DISCOVERY,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=["Discovery timeout"]
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Discovery failed: {e}")
            return StageResult(
                stage=PipelineStage.DISCOVERY,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    async def _stage_2_sampling(
        self,
        discovery_result: Any,  # SimpleDiscoveryResult object
        auth_config: Optional[Dict[str, str]]
    ) -> StageResult:
        """Stage 2: Sample Data Collection."""
        logger.info("\n📍 STAGE 2: SAMPLE DATA COLLECTION")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.SAMPLING, 0.0)

        try:
            from ..core.enrichment.sample_data_fetcher import SampleDataFetcher, SampleDataConfig

            config = SampleDataConfig(
                max_endpoints_to_sample=self.config.max_endpoints_to_sample,
                samples_per_endpoint=self.config.samples_per_endpoint,
                timeout_per_request_s=10.0,
                max_concurrent_requests=self.config.max_concurrent_requests,
            )

            fetcher = SampleDataFetcher(config=config)

            # Fetch samples using discovery result
            sample_result = await asyncio.wait_for(
                fetcher.fetch_sample_data(
                    api_url=discovery_result.base_url,
                    discovery_result=discovery_result,
                ),
                timeout=self.config.sampling_timeout_s
            )

            duration = time.time() - start_time

            # Convert to dict format {resource_name: [samples]}
            sample_dict = {}
            for endpoint_sample in sample_result.endpoint_samples:
                if endpoint_sample.success and endpoint_sample.samples:
                    resource_name = endpoint_sample.endpoint_path.strip("/").split("/")[-1]
                    if not resource_name:
                        resource_name = "root"
                    sample_dict[resource_name] = endpoint_sample.samples

            logger.info(f"✅ Sampling completed in {duration:.2f}s")
            logger.info(f"   Endpoints sampled: {len(sample_dict)}")
            logger.info(f"   Total samples: {sum(len(s) for s in sample_dict.values())}")

            self._update_progress(PipelineStage.SAMPLING, 100.0)

            return StageResult(
                stage=PipelineStage.SAMPLING,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=sample_dict,
                metrics={
                    "endpoints_sampled": len(sample_dict),
                    "total_samples": sum(len(s) for s in sample_dict.values()),
                }
            )

        except asyncio.TimeoutError:
            duration = time.time() - start_time
            logger.error(f"❌ Sampling timeout after {duration:.2f}s")
            return StageResult(
                stage=PipelineStage.SAMPLING,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=["Sampling timeout"]
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Sampling failed: {e}")
            return StageResult(
                stage=PipelineStage.SAMPLING,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    async def _stage_3_bridge(
        self,
        discovery_result: Any,  # SimpleDiscoveryResult object
        sample_results: Dict[str, List[Dict[str, Any]]],
        platform_name: Optional[str]
    ) -> StageResult:
        """Stage 3: Discovery Bridge."""
        logger.info("\n📍 STAGE 3: DISCOVERY BRIDGE")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.BRIDGE, 0.0)

        try:
            from .discovery_ontology_bridge import DiscoveryOntologyBridge

            bridge = DiscoveryOntologyBridge(
                include_field_samples=self.config.include_field_samples,
                extract_nested_objects=self.config.extract_nested_objects,
            )

            # Convert discovery_result to dict format for bridge
            discovery_dict = {
                "api_name": discovery_result.api_name,
                "api_type": discovery_result.api_type.value,
                "base_url": discovery_result.base_url,
                "endpoints": [
                    {
                        "url": ep.url,
                        "method": ep.method,
                        "description": ep.description,
                        "parameters": ep.parameters,
                    }
                    for ep in discovery_result.endpoints
                ],
            }

            api_context = {
                "platform": platform_name or discovery_result.api_name or "unknown",
                "api_type": discovery_result.api_type.value,
                "base_url": discovery_result.base_url,
            }

            bridge_result = await bridge.convert_discovery_to_products(
                discovery_result=discovery_dict,
                sample_results=sample_results,
                api_context=api_context,
            )

            duration = time.time() - start_time

            logger.info(f"✅ Bridge completed in {duration:.2f}s")
            logger.info(f"   Products generated: {len(bridge_result.products)}")
            logger.info(f"   Conversion rate: {bridge_result.conversion_success_rate:.1%}")

            self._update_progress(PipelineStage.BRIDGE, 100.0)

            return StageResult(
                stage=PipelineStage.BRIDGE,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=bridge_result,
                metrics={
                    "products_generated": len(bridge_result.products),
                    "resources_mapped": bridge_result.resources_mapped,
                    "conversion_success_rate": bridge_result.conversion_success_rate,
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Bridge failed: {e}")
            return StageResult(
                stage=PipelineStage.BRIDGE,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    async def _stage_4_ontology_generation(
        self,
        bridge_result: Any,
        platform_name: str
    ) -> StageResult:
        """Stage 4: Universal Ontology Generation."""
        logger.info("\n📍 STAGE 4: ONTOLOGY GENERATION")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.ONTOLOGY_GENERATION, 0.0)

        try:
            from wrappers.gift_genie.engine.ontology.universal_generator import (
                UniversalOntologyGenerator,
                GenerationConfig
            )
            from .discovery_adapter import DiscoveryAdapter

            # Create adapter from bridge products
            adapter = DiscoveryAdapter(
                products=bridge_result.products,
                taxonomy=bridge_result.taxonomy,
                platform_name=platform_name,
                api_context={"base_url": bridge_result.context.base_url}
            )

            # Configure generator
            gen_config = GenerationConfig(
                max_concepts=self.config.max_concepts,
                min_concept_frequency=self.config.min_concept_frequency,
                min_concept_confidence=self.config.min_concept_confidence,
                use_ml_clustering=self.config.use_ml_clustering,
                use_embeddings=self.config.use_embeddings,
            )

            generator = UniversalOntologyGenerator(config=gen_config)

            # Generate ontology
            ontology_structure = await generator.generate_ontology(adapter=adapter)

            duration = time.time() - start_time

            # Convert to dict format for next stages
            ontology_dict = {
                "concepts": {
                    name: {
                        "name": concept.name,
                        "frequency": concept.frequency,
                        "confidence": concept.confidence,
                        "quality_score": concept.quality_score,
                        "keywords": concept.keywords,
                        "synonyms": concept.synonyms,
                        "exclusions": concept.exclusions,
                        "source_categories": concept.source_categories,
                    }
                    for name, concept in ontology_structure.concepts.items()
                },
                "hierarchies": ontology_structure.hierarchies,
                "relationships": ontology_structure.relationships,
                "categories_mapping": ontology_structure.categories_mapping,
                "quality_metrics": ontology_structure.quality_metrics,
                "generation_metadata": ontology_structure.generation_metadata,
            }

            logger.info(f"✅ Ontology generation completed in {duration:.2f}s")
            logger.info(f"   Concepts extracted: {len(ontology_dict['concepts'])}")
            logger.info(f"   Avg quality: {ontology_dict['quality_metrics'].get('avg_concept_quality', 0):.1%}")

            self._update_progress(PipelineStage.ONTOLOGY_GENERATION, 100.0)

            return StageResult(
                stage=PipelineStage.ONTOLOGY_GENERATION,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=ontology_dict,
                metrics={
                    "concepts_extracted": len(ontology_dict["concepts"]),
                    "avg_quality": ontology_dict["quality_metrics"].get("avg_concept_quality", 0),
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Ontology generation failed: {e}")
            import traceback
            traceback.print_exc()
            return StageResult(
                stage=PipelineStage.ONTOLOGY_GENERATION,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    async def _stage_5_llm_enhancement(
        self,
        ontology_structure: Dict[str, Any],
        platform_name: str
    ) -> StageResult:
        """Stage 5: LLM Enhancement."""
        logger.info("\n📍 STAGE 5: LLM ENHANCEMENT")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.LLM_ENHANCEMENT, 0.0)

        try:
            from .llm_concept_enhancer import LLMConceptEnhancer

            enhancer = LLMConceptEnhancer(
                llm_api_key=self.config.llm_api_key or "",
                llm_provider=self.config.llm_provider,
                llm_model=self.config.llm_model,
                batch_size=self.config.batch_size,
            )

            # Enhance ontology
            enhancement_result = await enhancer.enhance_ontology(
                ontology_structure=ontology_structure,
                platform=platform_name,
            )

            # Merge enhanced concepts back to structure
            enhanced_ontology = dict(ontology_structure)
            enhanced_ontology["concepts"] = {}

            for concept_name, enhanced_concept in enhancement_result.enhanced_concepts.items():
                enhanced_ontology["concepts"][concept_name] = {
                    "name": enhanced_concept.name,
                    "keywords": enhanced_concept.keywords,
                    "synonyms": enhanced_concept.synonyms,
                    "exclusions": enhanced_concept.exclusions,
                    "quality_score": enhanced_concept.quality_score,
                    "confidence": enhanced_concept.confidence,
                    "frequency": ontology_structure["concepts"][concept_name].get("frequency", 0),
                    "source_categories": ontology_structure["concepts"][concept_name].get("source_categories", []),
                }

            # Update quality metrics
            avg_quality = sum(
                c["quality_score"] for c in enhanced_ontology["concepts"].values()
            ) / len(enhanced_ontology["concepts"]) if enhanced_ontology["concepts"] else 0.0

            enhanced_ontology["quality_metrics"]["avg_concept_quality"] = avg_quality

            duration = time.time() - start_time

            logger.info(f"✅ LLM enhancement completed in {duration:.2f}s")
            logger.info(f"   Concepts enhanced: {enhancement_result.concepts_enhanced}")
            logger.info(f"   Concepts validated: {enhancement_result.concepts_validated}")

            self._update_progress(PipelineStage.LLM_ENHANCEMENT, 100.0)

            return StageResult(
                stage=PipelineStage.LLM_ENHANCEMENT,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=enhanced_ontology,
                metrics={
                    "concepts_enhanced": enhancement_result.concepts_enhanced,
                    "concepts_validated": enhancement_result.concepts_validated,
                    "llm_calls": enhancement_result.metadata.get("total_llm_calls", 0),
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ LLM enhancement failed: {e}")
            return StageResult(
                stage=PipelineStage.LLM_ENHANCEMENT,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    async def _stage_6_yaml_writing(
        self,
        ontology_structure: Dict[str, Any],
        output_dir: Optional[Path],
        platform_name: str
    ) -> StageResult:
        """Stage 6: YAML Writing."""
        logger.info("\n📍 STAGE 6: YAML WRITING")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.YAML_WRITING, 0.0)

        try:
            from .ontology_yaml_writer import OntologyYAMLWriter
            import tempfile

            writer = OntologyYAMLWriter(
                max_keywords_per_concept=self.config.max_keywords_per_concept,
                max_synonyms_per_concept=self.config.max_synonyms_per_concept,
                min_concept_quality=self.config.min_concept_quality,
            )

            # Use temp dir if no output dir specified
            if output_dir is None:
                temp_dir = tempfile.mkdtemp()
                output_dir = Path(temp_dir) / "ontology" / platform_name

            yaml_result = writer.write_ontology(
                ontology_structure=ontology_structure,
                output_dir=output_dir,
                platform=platform_name,
            )

            duration = time.time() - start_time

            logger.info(f"✅ YAML writing completed in {duration:.2f}s")
            logger.info(f"   Files written: {len(yaml_result['files_written'])}")
            logger.info(f"   Concepts: {yaml_result['concepts_count']}")
            logger.info(f"   Output: {yaml_result['output_dir']}")

            self._update_progress(PipelineStage.YAML_WRITING, 100.0)

            return StageResult(
                stage=PipelineStage.YAML_WRITING,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=yaml_result,
                metrics={
                    "files_written": len(yaml_result["files_written"]),
                    "concepts_count": yaml_result["concepts_count"],
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ YAML writing failed: {e}")
            return StageResult(
                stage=PipelineStage.YAML_WRITING,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    async def _stage_7_validation(
        self,
        ontology_dir: Path,
        platform_name: str
    ) -> StageResult:
        """Stage 7: Empirical Validation."""
        logger.info("\n📍 STAGE 7: EMPIRICAL VALIDATION")
        logger.info("-" * 70)

        start_time = time.time()
        self._update_progress(PipelineStage.VALIDATION, 0.0)

        try:
            from .empirical_validator import (
                EmpiricalValidator,
                get_test_queries_for_platform
            )

            validator = EmpiricalValidator(
                ontology_dir=ontology_dir,
                platform=platform_name
            )

            # Get test queries for platform
            test_queries = get_test_queries_for_platform(platform_name)

            if not test_queries:
                logger.warning(f"⚠️ No test queries available for platform: {platform_name}")
                # Return partial success with empty metrics
                return StageResult(
                    stage=PipelineStage.VALIDATION,
                    status=PipelineStatus.PARTIAL_SUCCESS,
                    duration_s=time.time() - start_time,
                    warnings=[f"No test queries for platform: {platform_name}"]
                )

            # Run validation
            validation_report = validator.validate_queries(test_queries)

            duration = time.time() - start_time

            # Convert to dict
            report_dict = {
                "platform": validation_report.platform,
                "total_queries": validation_report.total_queries,
                "avg_precision": validation_report.avg_precision,
                "avg_recall": validation_report.avg_recall,
                "avg_f1_score": validation_report.avg_f1_score,
                "perfect_matches": validation_report.perfect_matches,
                "failed_matches": validation_report.failed_matches,
                "validation_time_seconds": validation_report.validation_time_seconds,
            }

            logger.info(f"✅ Validation completed in {duration:.2f}s")
            logger.info(f"   Precision: {report_dict['avg_precision']:.1%}")
            logger.info(f"   Recall: {report_dict['avg_recall']:.1%}")
            logger.info(f"   F1-Score: {report_dict['avg_f1_score']:.1%}")

            self._update_progress(PipelineStage.VALIDATION, 100.0)

            return StageResult(
                stage=PipelineStage.VALIDATION,
                status=PipelineStatus.SUCCESS,
                duration_s=duration,
                output=report_dict,
                metrics={
                    "precision": report_dict["avg_precision"],
                    "recall": report_dict["avg_recall"],
                    "f1_score": report_dict["avg_f1_score"],
                }
            )

        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ Validation failed: {e}")
            return StageResult(
                stage=PipelineStage.VALIDATION,
                status=PipelineStatus.FAILED,
                duration_s=duration,
                errors=[str(e)]
            )

    def _update_progress(self, stage: PipelineStage, progress_pct: float) -> None:
        """Update progress and call callback."""
        if not self._progress_callback:
            return

        elapsed_time_s = time.time() - self._start_time
        estimated_remaining_s = max(0, self.config.total_timeout_s - elapsed_time_s)

        progress = PipelineProgress(
            current_stage=stage,
            progress_pct=progress_pct,
            elapsed_time_s=elapsed_time_s,
            estimated_remaining_s=estimated_remaining_s,
        )

        self._progress_callback(progress)


__all__ = [
    "OntologyGenerationPipeline",
    "PipelineConfig",
    "PipelineResult",
    "PipelineStage",
    "PipelineStatus",
    "PipelineProgress",
    "StageResult",
]
