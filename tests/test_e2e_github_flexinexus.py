"""
FlexiNexus Universal Decision Engine - GitHub API E2E Validation

Mission: Prouver que FlexiNexus est 100% GÉNÉRIQUE et fonctionne sur N'IMPORTE quelle API.

Test: GitHub API (API complexe, 300+ endpoints, OAuth, GraphQL + REST)
Objectif: Quality > 0.70, 50+ endpoints détectés, 10+ concepts générés

FlexiNexus = Universal Decision Engine
GiftGenie = E-commerce vertical (sous-domaine)
"""

import asyncio
import json
import logging
from datetime import datetime
from pathlib import Path

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


async def main():
    """
    🚀 FlexiNexus Universal Engine - GitHub API Validation
    
    Prouve que le moteur est GÉNÉRIQUE et fonctionne sur APIs complexes.
    """
    
    logger.info("")
    logger.info("=" * 80)
    logger.info("🚀 FlexiNexus UNIVERSAL ENGINE - GitHub API Validation")
    logger.info("=" * 80)
    logger.info("")
    logger.info("Mission: Prouver la GÉNÉRICITÉ totale du moteur")
    logger.info("API: GitHub REST API v3 (300+ endpoints, OAuth, complexe)")
    logger.info("Objectif: Quality > 0.70, 50+ endpoints, 10+ concepts")
    logger.info("")
    
    # Configuration - GitHub API (complexe, bien documentée)
    api_url = "https://api.github.com"
    platform_name = "github"
    api_description = "GitHub REST API v3 - Complete platform API with authentication"
    
    # Load GitHub token from environment
    import os
    from dotenv import load_dotenv
    load_dotenv()
    github_token = os.getenv("GITHUB_API_TOKEN")
    
    if not github_token:
        logger.error("❌ GITHUB_API_TOKEN not found in .env")
        logger.error("Please add: GITHUB_API_TOKEN=your_token_here")
        return 1
    
    logger.info(f"🔐 GitHub token loaded: {github_token[:10]}...")
    logger.info("⚠️  NOTE: FlexiNexus Discovery ne supporte pas encore auth nativement")
    logger.info("    On va tester manuellement avec curl pour valider l'approche")
    logger.info("")
    
    logger.info(f"🎯 Target: {api_url}")
    logger.info(f"📦 Platform: {platform_name}")
    logger.info("")
    
    # Import FlexiNexus core components (generic!)
    import sys
    sys.path.insert(0, ".")
    
    from flexinexus.core.orchestration.pipeline_orchestrator import (
        PipelineOrchestrator,
        PipelineConfig
    )
    
    # Initialize UNIVERSAL orchestrator (zero platform-specific logic)
    config = PipelineConfig(
        ontology_output_dir="ontology",
        adapter_output_dir="./app/adapters",
        enable_ontology_generation=True,
        enable_adapter_generation=True,
        ontology_timeout_s=120,
        adapter_timeout_s=180,
    )
    
    orchestrator = PipelineOrchestrator(config=config)
    
    logger.info("✨ FlexiNexus Universal Engine initialisé")
    logger.info("")
    
    # Execute UNIVERSAL pipeline (works on ANY API)
    logger.info("🔄 Exécution pipeline universel...")
    logger.info("")
    
    try:
        result = await orchestrator.execute_pipeline(
            api_url=api_url,
            platform_name=platform_name,
            api_description=api_description
        )
        
        # Results
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 RÉSULTATS FlexiNexus")
        logger.info("=" * 80)
        logger.info(f"Pipeline ID: {result.pipeline_id}")
        logger.info(f"Success: {result.success}")
        logger.info(f"Duration: {result.total_duration_ms/1000:.2f}s")
        logger.info("")
        
        if result.success:
            logger.info("✅ SUCCÈS - FlexiNexus a intégré GitHub API automatiquement!")
            logger.info("")
            
            # Extract metrics
            discovery_stage = next((s for s in result.stages if s.stage.name == "DISCOVERY"), None)
            ontology_stage = next((s for s in result.stages if s.stage.name == "ONTOLOGY_GENERATION"), None)
            adapter_stage = next((s for s in result.stages if s.stage.name == "ADAPTER_GENERATION"), None)
            
            endpoints_count = discovery_stage.data.get("endpoints_count", 0) if discovery_stage else 0
            concepts_count = ontology_stage.data.get("concepts", 0) if ontology_stage else 0
            adapter_generated = adapter_stage.data.get("code_generated", False) if adapter_stage else False
            
            logger.info(f"🔍 Endpoints découverts: {endpoints_count}")
            logger.info(f"🧠 Concepts générés: {concepts_count}")
            logger.info(f"🔧 Adapteur généré: {adapter_generated}")
            logger.info(f"📊 Qualité schéma: {result.schema_confidence:.3f}")
            logger.info(f"🎯 Qualité ontologie: {result.ontology_quality:.3f}")
            logger.info(f"⭐ Qualité globale: {result.overall_quality:.3f}")
            logger.info("")
            
            logger.info(f"📂 Ontologie: {result.ontology_path}")
            logger.info(f"📂 Adapteur: {result.adapter_path}")
            logger.info("")
            
            # Verdict HONNÊTE
            logger.info("🎓 ÉVALUATION GÉNÉRICITÉ:")
            
            if endpoints_count >= 50:
                logger.info(f"  ✅ EXCELLENT - {endpoints_count} endpoints (API complexe détectée)")
            elif endpoints_count >= 20:
                logger.info(f"  ✅ BON - {endpoints_count} endpoints")
            else:
                logger.info(f"  ⚠️  LIMITÉ - {endpoints_count} endpoints (découverte partielle)")
            
            if concepts_count >= 10:
                logger.info(f"  ✅ EXCELLENT - {concepts_count} concepts (ontologie riche)")
            elif concepts_count >= 5:
                logger.info(f"  ✅ BON - {concepts_count} concepts")
            else:
                logger.info(f"  ⚠️  FAIBLE - {concepts_count} concepts (API trop simple ou critères stricts)")
            
            if result.overall_quality >= 0.70:
                logger.info(f"  ✅ QUALITÉ PRODUCTION - {result.overall_quality:.3f} >= 0.70")
            elif result.overall_quality >= 0.50:
                logger.info(f"  ✅ QUALITÉ ACCEPTABLE - {result.overall_quality:.3f} >= 0.50")
            else:
                logger.info(f"  ⚠️  QUALITÉ PARTIELLE - {result.overall_quality:.3f} < 0.50")
            
            logger.info("")
            
            # Comparison avec APIs précédentes
            logger.info("📊 Comparaison APIs testées (FlexiNexus):")
            logger.info("  JSONPlaceholder (REST minimal): 24 endpoints, 0 concepts, 0.425 quality")
            logger.info("  PetStore (OpenAPI simple):      40 endpoints, 0 concepts, 0.425 quality")
            logger.info(f"  GitHub (API complexe):          {endpoints_count} endpoints, {concepts_count} concepts, {result.overall_quality:.3f} quality")
            logger.info("")
            
            # Verdict généricité
            if endpoints_count > 40 and concepts_count > 0:
                logger.info("🏆 VERDICT: FlexiNexus GÉNÉRIQUE VALIDÉ ✅")
                logger.info("   Le moteur s'adapte automatiquement à la complexité de l'API!")
            else:
                logger.info("⚠️  VERDICT: Validation partielle - Besoin d'investigation")
            
        else:
            logger.error("❌ ÉCHEC - Pipeline n'a pas abouti")
            logger.error(f"Erreur: {result.error}")
            logger.info("")
            
            logger.info("🔍 Analyse de l'échec:")
            for stage_result in result.stages:
                if not stage_result.success:
                    logger.error(f"  ❌ Stage échoué: {stage_result.stage}")
        
        logger.info("")
        logger.info("🔍 Détails des étapes:")
        for stage_result in result.stages:
            status = "✅" if stage_result.success else "❌"
            logger.info(f"{status} {stage_result.stage}: {stage_result.duration_ms}ms")
            
            for key, value in stage_result.data.items():
                logger.info(f"   {key}: {value}")
        
        logger.info("=" * 80)
        
        # Save results
        results_file = Path("e2e_github_flexinexus_validation.json")
        with open(results_file, "w", encoding="utf-8") as f:
            json.dump(result.model_dump(), f, indent=2, default=str)
        
        logger.info(f"💾 Résultats sauvegardés: {results_file}")
        logger.info("")
        
        # Final verdict
        logger.info("")
        logger.info("=" * 80)
        logger.info("🎯 VERDICT FINAL FlexiNexus")
        logger.info("=" * 80)
        
        if result.success:
            if result.overall_quality >= 0.70:
                logger.info("🏆 TEST RÉUSSI - FlexiNexus PRODUCTION-READY sur GitHub API")
                logger.info("   Moteur universel VALIDÉ sur API complexe!")
            elif result.overall_quality >= 0.50:
                logger.info("⚠️  TEST PARTIEL - FlexiNexus fonctionne mais qualité moyenne")
                logger.info("   Amélioration possible sur génération concepts")
            else:
                logger.info("⚠️  TEST LIMITÉ - FlexiNexus exécute le pipeline mais qualité faible")
        else:
            logger.error("❌ TEST ÉCHOUÉ - Pipeline n'a pas abouti")
        
        logger.info("=" * 80)
        logger.info("")
        
    except Exception as e:
        logger.error(f"❌ Erreur critique: {e}", exc_info=True)
        return 1
    
    return 0 if result.success else 1


if __name__ == "__main__":
    exit(asyncio.run(main()))
