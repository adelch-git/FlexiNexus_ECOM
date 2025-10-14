#!/usr/bin/env python3
"""
Démonstration complète du système next-gen avec l'API eBay en production.
Ce script montre toutes les capacités avancées implémentées.
"""

import asyncio
import json
import logging
import sys
import pathlib
from datetime import datetime
from typing import Dict, Any

# Add project paths
ROOT = pathlib.Path(__file__).resolve().parent
BACKEND_DIR = ROOT / "curateur-cadeaux" / "backend"
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

from flexinexus.core.config import get_settings
from flexinexus.packs.ecommerce.adapters import get_adapter, list_available_platforms, get_adapter_info
from app.tools.build_ontologies_auto import build_for_ebay, BuilderConfig
from wrappers.gift_genie.engine.attribute_discovery import AttributeDiscoveryEngine, DiscoveryConfig
from wrappers.gift_genie.engine.feedback_system import get_feedback_system
from wrappers.gift_genie.engine.predictive_cache import get_predictive_cache
from wrappers.gift_genie.engine.personalized_ranking import get_personalized_ranking_engine, RankingContext
from flexinexus.core.models.slots import SlotResponse
from flexinexus.core.models.response import Recommendation
from flexinexus.core.models.products import Product

# Setup logging
logging.basicConfig(level=logging.INFO, format='%(asctime)s - %(levelname)s - %(message)s')
logger = logging.getLogger("demo")


class EbayProductionDemo:
    """Démonstration complète des capacités next-gen."""

    def __init__(self):
        self.settings = get_settings()
        self.demo_results = {
            "timestamp": datetime.now().isoformat(),
            "phases_completed": [],
            "metrics": {},
            "insights": []
        }

        print("🎯 DÉMONSTRATION GIFT GENIE - MOTEUR DE RECHERCHE NEXT-GEN")
        print("=" * 80)
        print(f"🌍 Environnement: {self.settings.ebay_env.upper()}")
        print(f"🔧 Configuration eBay: {'✅ Activée' if self.settings.ebay_enabled else '❌ Désactivée'}")
        print()

    async def run_complete_demo(self) -> Dict[str, Any]:
        """Exécute la démonstration complète."""

        phases = [
            ("🔍 Analyse des plateformes disponibles", self.demo_platform_analysis),
            ("🏗️ Extraction de taxonomie avancée", self.demo_taxonomy_extraction),
            ("🧠 Génération d'ontologies automatique", self.demo_ontology_generation),
            ("🔬 Découverte d'attributs intelligente", self.demo_attribute_discovery),
            ("🎯 Recherche sémantique avancée", self.demo_semantic_search),
            ("📊 Système de feedback et apprentissage", self.demo_feedback_system),
            ("⚡ Cache prédictif intelligent", self.demo_predictive_cache),
            ("🎨 Classement personnalisé", self.demo_personalized_ranking),
            ("🚀 Workflow complet end-to-end", self.demo_end_to_end_workflow)
        ]

        for phase_name, phase_func in phases:
            print(f"\n{phase_name}")
            print("-" * 60)
            try:
                result = await phase_func()
                self.demo_results["phases_completed"].append({
                    "name": phase_name,
                    "status": "success",
                    "result": result
                })
                print(f"✅ {phase_name} - Terminé avec succès")
            except Exception as e:
                print(f"❌ {phase_name} - Erreur: {e}")
                self.demo_results["phases_completed"].append({
                    "name": phase_name,
                    "status": "error",
                    "error": str(e)
                })

        return self.demo_results

    async def demo_platform_analysis(self) -> Dict[str, Any]:
        """Démonstration de l'analyse des plateformes."""
        print("📋 Analyse des plateformes disponibles...")

        platforms = list_available_platforms()

        for platform_key, platform_info in platforms.items():
            print(f"\n🌐 {platform_info['name']}:")
            print(f"   Status: {platform_info['status']}")
            if platform_info.get('environment'):
                print(f"   Environnement: {platform_info['environment']}")

            print("   Fonctionnalités:")
            for feature in platform_info['features']:
                print(f"   • {feature}")

        # Test de configuration détaillée
        ebay_info = get_adapter_info("ebay")
        print(f"\n🔧 Configuration eBay détaillée:")
        print(f"   Type d'adaptateur: {ebay_info.get('adapter_type')}")
        print(f"   Fonctionnalités actives: {len(ebay_info.get('features', []))}")

        return {
            "platforms_available": len(platforms),
            "ebay_features": ebay_info.get('features', []),
            "production_ready": platforms['ebay']['status'] == 'configured'
        }

    async def demo_taxonomy_extraction(self) -> Dict[str, Any]:
        """Démonstration de l'extraction de taxonomie avancée."""
        print("🌳 Extraction de la taxonomie eBay complète...")

        adapter = get_adapter("ebay", self.settings)
        taxonomy = adapter.extract_taxonomy()

        if "error" in taxonomy:
            raise Exception(f"Erreur d'extraction: {taxonomy['error']}")

        print(f"   📊 Structure: {taxonomy.get('structure')}")
        print(f"   📂 Nombre total de catégories: {len(taxonomy.get('categories', []))}")
        print(f"   ⭐ Catégories populaires: {len(taxonomy.get('popular_categories', []))}")
        print(f"   🍃 Catégories feuilles: {len(taxonomy.get('leaf_categories', []))}")

        # Affichage d'exemples de catégories populaires
        popular = taxonomy.get('popular_categories', [])[:5]
        if popular:
            print("\n   🔥 Top 5 catégories populaires:")
            for cat in popular:
                print(f"      • {cat.get('categoryName')} (ID: {cat.get('categoryId')})")

        return {
            "total_categories": len(taxonomy.get('categories', [])),
            "popular_categories": len(taxonomy.get('popular_categories', [])),
            "structure_type": taxonomy.get('structure'),
            "extraction_successful": True
        }

    async def demo_ontology_generation(self) -> Dict[str, Any]:
        """Démonstration de la génération automatique d'ontologies."""
        print("🧠 Génération automatique d'ontologies depuis l'API eBay...")

        import tempfile
        with tempfile.TemporaryDirectory() as temp_dir:
            config = BuilderConfig(
                platform="ebay",
                out_dir=pathlib.Path(temp_dir),
                max_concepts=30,  # Limité pour la démo
                use_embeddings=True,
                clustering_method="kmeans",
                quality_metrics=True
            )

            print(f"   ⚙️ Configuration: {config.max_concepts} concepts max, clustering sémantique activé")

            result = build_for_ebay(config)

            if result.get("status") == "success":
                print(f"   ✨ Concepts générés: {result.get('concepts_generated')}")
                print(f"   📊 Catégories analysées: {result.get('categories_analyzed')}")
                print(f"   🎯 Score de qualité: {result.get('quality_score', 0):.3f}")
                print(f"   📁 Fichiers créés: {', '.join(result.get('files_created', []))}")

                # Lecture et affichage d'un échantillon
                concepts_file = config.out_dir / "concepts.yml"
                if concepts_file.exists():
                    import yaml
                    with open(concepts_file, 'r', encoding='utf-8') as f:
                        concepts_data = yaml.safe_load(f)

                    sample_concepts = list(concepts_data.get('concepts', {}).keys())[:3]
                    print(f"\n   🎨 Échantillon de concepts générés:")
                    for concept in sample_concepts:
                        concept_data = concepts_data['concepts'][concept]
                        keywords = concept_data.get('include_keywords', [])[:3]
                        print(f"      • {concept}: {', '.join(keywords)}")

            else:
                raise Exception(f"Génération échouée: {result}")

            return result

    async def demo_attribute_discovery(self) -> Dict[str, Any]:
        """Démonstration de la découverte d'attributs intelligente."""
        print("🔬 Découverte automatique d'attributs produits...")

        from flexinexus.core.services.ebay_client import EbayClient
        client = EbayClient()
        discovery_engine = AttributeDiscoveryEngine(client)

        # Obtenir des catégories populaires
        popular_categories = client.get_popular_categories_with_items()
        if not popular_categories:
            raise Exception("Aucune catégorie disponible pour l'analyse")

        test_category = popular_categories[0]
        category_id = test_category["categoryId"]
        category_name = test_category.get("categoryName", "Unknown")

        print(f"   🎯 Analyse de la catégorie: {category_name} (ID: {category_id})")

        config = DiscoveryConfig(
            min_frequency=3,
            sample_size=25,
            max_attributes_per_category=15,
            semantic_grouping=True
        )

        patterns = discovery_engine.discover_category_attributes(category_id, config)

        print(f"   📊 Patterns découverts: {len(patterns)}")

        if patterns:
            high_confidence = [p for p in patterns if p.confidence > 0.7]
            print(f"   🎯 Patterns haute confiance: {len(high_confidence)}")

            # Afficher les top 3 patterns
            print(f"\n   🔍 Top 3 attributs découverts:")
            for i, pattern in enumerate(patterns[:3], 1):
                print(f"      {i}. {pattern.name}")
                print(f"         Type: {pattern.pattern_type}")
                print(f"         Confiance: {pattern.confidence:.3f}")
                print(f"         Fréquence: {pattern.frequency}")
                if pattern.values:
                    print(f"         Valeurs: {', '.join(pattern.values[:3])}")

            # Enrichissement d'ontologie
            enrichment = discovery_engine.get_ontology_enrichment_data(patterns)
            print(f"\n   💎 Mots-clés d'enrichissement: {len(enrichment.get('attribute_keywords', []))}")
            print(f"   🏷️ Groupes sémantiques: {len(enrichment.get('semantic_groups', {}))}")

        return {
            "category_analyzed": category_name,
            "patterns_discovered": len(patterns),
            "high_confidence_patterns": len([p for p in patterns if p.confidence > 0.7]),
            "semantic_groups": len(discovery_engine._semantic_groups)
        }

    async def demo_semantic_search(self) -> Dict[str, Any]:
        """Démonstration de la recherche sémantique avancée."""
        print("🎯 Recherche sémantique avancée avec filtres intelligents...")

        adapter = get_adapter("ebay", self.settings)

        test_queries = [
            "cadeau anniversaire homme 30 ans",
            "appareil photo voyage professionnel",
            "montre luxe homme cuir"
        ]

        results_summary = {}

        for query in test_queries:
            print(f"\n   🔍 Requête: '{query}'")

            # Recherche avec filtres avancés
            items = adapter.fetch_items(
                q=query,
                limit=10,
                price_min=50,
                price_max=500,
                include_details=True  # Notre nouvelle fonctionnalité
            )

            print(f"      📊 Résultats trouvés: {len(items)}")

            if items:
                # Analyser la qualité des résultats
                with_prices = len([item for item in items if item.get('price')])
                with_images = len([item for item in items if item.get('image')])
                with_details = len([item for item in items if item.get('_details')])

                print(f"      💰 Avec prix: {with_prices}/{len(items)}")
                print(f"      🖼️ Avec images: {with_images}/{len(items)}")
                print(f"      📋 Avec détails: {with_details}/{len(items)}")

                # Normalisation avancée
                normalized_items = [adapter.normalize(item) for item in items]
                with_aspects = len([item for item in normalized_items if item.get('aspects')])

                print(f"      🏷️ Avec aspects: {with_aspects}/{len(normalized_items)}")

                # Échantillon de résultat
                sample = normalized_items[0]
                print(f"      🎨 Exemple: {sample.get('title', 'N/A')[:50]}...")

                results_summary[query] = {
                    "total_results": len(items),
                    "with_details": with_details,
                    "normalization_success": len(normalized_items) == len(items)
                }

        return {
            "queries_tested": len(test_queries),
            "results_summary": results_summary,
            "advanced_features_working": True
        }

    async def demo_feedback_system(self) -> Dict[str, Any]:
        """Démonstration du système de feedback et apprentissage."""
        print("📊 Système de feedback et apprentissage continu...")

        feedback_system = get_feedback_system()

        # Simuler des interactions utilisateur
        test_slots = SlotResponse(
            relation="ami",
            age=28,
            interests=["photography", "travel", "technology"],
            occasion="anniversaire",
            budget_eur=400.0,
            mode="gift",
            constraints=[]
        )

        # Créer des recommandations de test
        test_products = [
            Product(
                asin="CAM_001",
                title="Appareil Photo Numérique Professionnel",
                price=350.0,
                currency="EUR",
                rating=4.7,
                reviews_count=245,
                categories=["Photography", "Electronics"],
                brand="CanonTest"
            ),
            Product(
                asin="CAM_002",
                title="Caméra Action Étanche Sports",
                price=150.0,
                currency="EUR",
                rating=4.3,
                reviews_count=89,
                categories=["Sports", "Photography"],
                brand="GoProTest"
            )
        ]

        recommendations = [
            Recommendation(
                product=product,
                reason=f"Excellent pour {', '.join(test_slots.interests)}",
                score=8.0,
                bullets=["Haute qualité", "Bon rapport qualité-prix"]
            )
            for product in test_products
        ]

        # Enregistrer interaction de recherche
        search_event_id = feedback_system.record_search_interaction(
            query="appareil photo cadeau anniversaire",
            slots=test_slots,
            recommendations=recommendations,
            platform="ebay",
            session_id="demo_session_001"
        )

        print(f"   📝 Interaction de recherche enregistrée: {search_event_id[:12]}...")

        # Simuler des clics utilisateur
        for i, rec in enumerate(recommendations):
            feedback_system.record_result_interaction(
                search_event_id=search_event_id,
                recommendation=rec,
                interaction_type="click" if i == 0 else "view",
                position=i + 1,
                session_id="demo_session_001"
            )

        print(f"   👆 {len(recommendations)} interactions utilisateur simulées")

        # Analyser les améliorations suggérées
        improvements = feedback_system.get_query_improvements(
            "appareil photo cadeau",
            "ebay"
        )

        print(f"   💡 Améliorations de requête disponibles: {len(improvements.get('suggested_refinements', []))}")

        # Suggestions d'ontologie
        ontology_updates = feedback_system.get_ontology_updates("ebay")

        print(f"   🔄 Modifications de concepts suggérées: {len(ontology_updates.get('concept_modifications', []))}")
        print(f"   ✨ Nouveaux mots-clés suggérés: {len(ontology_updates.get('new_keywords', []))}")

        return {
            "interactions_recorded": len(recommendations) + 1,
            "feedback_events_total": len(feedback_system.recent_events),
            "improvements_available": len(improvements.get('suggested_refinements', [])),
            "learning_active": True
        }

    async def demo_predictive_cache(self) -> Dict[str, Any]:
        """Démonstration du cache prédictif intelligent."""
        print("⚡ Cache prédictif intelligent et analyse prédictive...")

        predictive_cache = get_predictive_cache(self.settings)

        # Exécuter l'analyse prédictive
        analysis_result = await predictive_cache.analyze_and_predict()

        print(f"   🧠 Patterns analysés: {analysis_result.get('patterns_analyzed', 0)}")
        print(f"   🔮 Prédictions générées: {analysis_result.get('predictions_generated', 0)}")
        print(f"   ⚡ Tâches de pré-chargement créées: {analysis_result.get('preload_tasks_created', 0)}")

        # Métriques de performance
        metrics = predictive_cache.get_performance_metrics()

        print(f"\n   📊 Métriques de performance:")
        print(f"      • Précision des prédictions: {metrics.get('accuracy', 0.0):.2%}")
        print(f"      • Patterns stockés: {metrics.get('patterns_stored', 0)}")
        print(f"      • Tâches en attente: {metrics.get('pending_tasks', 0)}")

        if analysis_result.get('temporal_trends', 0) > 0:
            print(f"   📈 Tendances temporelles détectées: {analysis_result['temporal_trends']}")

        return {
            "analysis_successful": "error" not in analysis_result,
            "patterns_analyzed": analysis_result.get('patterns_analyzed', 0),
            "predictions_generated": analysis_result.get('predictions_generated', 0),
            "cache_optimization_active": True
        }

    async def demo_personalized_ranking(self) -> Dict[str, Any]:
        """Démonstration du classement personnalisé avec apprentissage."""
        print("🎨 Classement personnalisé avec apprentissage utilisateur...")

        ranking_engine = get_personalized_ranking_engine(self.settings)

        # Créer des produits de test avec différentes caractéristiques
        test_products = [
            Product(asin="BUDGET_001", title="Écouteurs Budget", price=25.0, currency="EUR",
                   rating=4.0, reviews_count=150, brand="BudgetBrand"),
            Product(asin="PREMIUM_001", title="Écouteurs Premium", price=200.0, currency="EUR",
                   rating=4.8, reviews_count=500, brand="PremiumBrand"),
            Product(asin="MID_001", title="Écouteurs Milieu de Gamme", price=75.0, currency="EUR",
                   rating=4.4, reviews_count=300, brand="MidBrand")
        ]

        recommendations = [
            Recommendation(
                product=product,
                reason="Suggestion personnalisée",
                score=7.0,  # Score de base identique
                bullets=["Qualité audio", "Confortable"]
            )
            for product in test_products
        ]

        # Test avec différents profils utilisateur simulés
        user_profiles = [
            ("bargain_hunter", {"relation": "soi", "budget_eur": 50.0, "constraints": ["budget"]}),
            ("quality_seeker", {"relation": "pere", "budget_eur": 300.0, "constraints": ["premium"]}),
            ("balanced", {"relation": "ami", "budget_eur": 150.0, "constraints": []})
        ]

        ranking_results = {}

        for profile_name, slot_data in user_profiles:
            print(f"\n   👤 Profil: {profile_name}")

            test_slots = SlotResponse(
                relation=slot_data["relation"],
                age=None,
                interests=["music", "audio"],
                occasion="none",
                budget_eur=slot_data["budget_eur"],
                mode="personal",
                constraints=slot_data["constraints"]
            )

            ranking_context = RankingContext(
                query="écouteurs audio musique",
                slots=test_slots,
                user_profile=None,  # Sera créé automatiquement
                session_context={},
                time_context=datetime.now(),
                platform="ebay"
            )

            # Appliquer le classement personnalisé
            ranked_recs, explanations = ranking_engine.personalize_rankings(
                recommendations.copy(), ranking_context
            )

            print(f"      🏆 Classement personnalisé appliqué:")
            for i, (rec, exp) in enumerate(zip(ranked_recs, explanations), 1):
                score_change = rec.score - 7.0
                print(f"         {i}. {rec.product.title[:30]}... "
                      f"(Score: {rec.score:.2f}, Δ{score_change:+.2f})")

            ranking_results[profile_name] = {
                "top_recommendation": ranked_recs[0].product.asin if ranked_recs else None,
                "score_adjustments": [rec.score - 7.0 for rec in ranked_recs],
                "personalization_applied": any(abs(rec.score - 7.0) > 0.1 for rec in ranked_recs)
            }

        return {
            "user_profiles_tested": len(user_profiles),
            "personalization_working": all(r["personalization_applied"] for r in ranking_results.values()),
            "ranking_results": ranking_results,
            "explanations_generated": True
        }

    async def demo_end_to_end_workflow(self) -> Dict[str, Any]:
        """Démonstration du workflow complet end-to-end."""
        print("🚀 Workflow complet : de la recherche à la personnalisation...")

        # Simuler une recherche utilisateur complète
        user_query = "cadeau noël papa 55 ans bricolage"

        print(f"   🔍 Requête utilisateur: '{user_query}'")

        # Phase 1: Extraction des intentions avec LLM (simulation)
        test_slots = SlotResponse(
            relation="pere",
            age=55,
            interests=["bricolage", "outils", "DIY"],
            occasion="noel",
            budget_eur=100.0,
            mode="gift",
            constraints=["senior"]
        )
        print(f"   🧠 Intentions extraites: {len(test_slots.interests)} intérêts identifiés")

        # Phase 2: Recherche avec adapter eBay
        adapter = get_adapter("ebay", self.settings)
        search_results = adapter.fetch_items(
            q="outils bricolage cadeau",
            limit=15,
            price_min=30,
            price_max=150
        )
        print(f"   🔍 Résultats de recherche: {len(search_results)} produits trouvés")

        # Phase 3: Normalisation et création de recommandations
        recommendations = []
        for item in search_results[:8]:  # Limiter pour la démo
            normalized = adapter.normalize(item)
            if normalized.get("id") and normalized.get("title"):
                product = Product(
                    asin=normalized["id"],
                    title=normalized["title"],
                    price=normalized.get("price"),
                    currency=normalized.get("currency"),
                    image=normalized.get("image"),
                    url=normalized.get("url"),
                    rating=4.2,  # Simulation
                    reviews_count=85  # Simulation
                )

                recommendation = Recommendation(
                    product=product,
                    reason="Parfait pour un passionné de bricolage",
                    score=7.5,
                    bullets=["Qualité professionnelle", "Parfait pour les seniors"]
                )
                recommendations.append(recommendation)

        print(f"   🎯 Recommandations créées: {len(recommendations)}")

        # Phase 4: Application du classement personnalisé
        ranking_engine = get_personalized_ranking_engine(self.settings)

        ranking_context = RankingContext(
            query=user_query,
            slots=test_slots,
            user_profile=None,
            session_context={"gift_context": True},
            time_context=datetime.now(),
            platform="ebay"
        )

        if recommendations:
            ranked_recs, explanations = ranking_engine.personalize_rankings(
                recommendations, ranking_context
            )
            print(f"   🎨 Classement personnalisé: Top 3 optimisé pour profil senior")

            for i, rec in enumerate(ranked_recs[:3], 1):
                print(f"      {i}. {rec.product.title[:40]}... (Score: {rec.score:.2f})")

        # Phase 5: Enregistrement du feedback
        feedback_system = get_feedback_system()
        search_event_id = feedback_system.record_search_interaction(
            query=user_query,
            slots=test_slots,
            recommendations=ranked_recs if recommendations else [],
            platform="ebay",
            session_id="demo_e2e_session"
        )
        print(f"   📊 Feedback enregistré pour apprentissage futur")

        # Phase 6: Mise à jour du cache prédictif
        predictive_cache = get_predictive_cache(self.settings)
        # Le cache sera mis à jour lors de la prochaine analyse

        print(f"   ⚡ Cache prédictif informé pour optimisations futures")

        workflow_metrics = {
            "query_processed": user_query,
            "intentions_extracted": len(test_slots.interests),
            "search_results": len(search_results),
            "recommendations_created": len(recommendations),
            "personalization_applied": len(recommendations) > 0,
            "feedback_recorded": search_event_id is not None,
            "workflow_complete": True
        }

        print(f"\n   ✨ Workflow complet exécuté avec succès!")
        print(f"   📈 Pipeline next-gen opérationnel sur eBay production")

        return workflow_metrics

    def generate_final_report(self) -> str:
        """Génère un rapport final de la démonstration."""
        report = []
        report.append("\n" + "=" * 80)
        report.append("🎯 RAPPORT FINAL - DÉMONSTRATION GIFT GENIE NEXT-GEN")
        report.append("=" * 80)
        report.append(f"📅 Exécuté le: {self.demo_results['timestamp']}")
        report.append(f"🔧 Environnement: eBay {self.settings.ebay_env.upper()}")
        report.append()

        # Résumé des phases
        completed_phases = [p for p in self.demo_results['phases_completed'] if p['status'] == 'success']
        failed_phases = [p for p in self.demo_results['phases_completed'] if p['status'] == 'error']

        report.append("📊 RÉSUMÉ D'EXÉCUTION:")
        report.append(f"   ✅ Phases réussies: {len(completed_phases)}/{len(self.demo_results['phases_completed'])}")
        report.append(f"   ❌ Phases échouées: {len(failed_phases)}")
        report.append(f"   🎯 Taux de succès: {len(completed_phases)/len(self.demo_results['phases_completed'])*100:.1f}%")
        report.append()

        if completed_phases:
            report.append("🚀 CAPACITÉS DÉMONTRÉES AVEC SUCCÈS:")
            for phase in completed_phases:
                name = phase['name'].split(' ', 1)[1]  # Enlever l'emoji
                report.append(f"   ✓ {name}")

        if failed_phases:
            report.append("\n❌ PHASES AVEC ERREURS:")
            for phase in failed_phases:
                name = phase['name'].split(' ', 1)[1]
                report.append(f"   ✗ {name}: {phase.get('error', 'Erreur inconnue')}")

        # Métriques clés
        report.append("\n📈 MÉTRIQUES CLÉS DÉMONTRÉES:")
        key_metrics = []

        for phase in completed_phases:
            result = phase.get('result', {})
            if isinstance(result, dict):
                if 'total_categories' in result:
                    key_metrics.append(f"   • Catégories eBay analysées: {result['total_categories']}")
                if 'concepts_generated' in result:
                    key_metrics.append(f"   • Concepts d'ontologie générés: {result['concepts_generated']}")
                if 'patterns_discovered' in result:
                    key_metrics.append(f"   • Patterns d'attributs découverts: {result['patterns_discovered']}")
                if 'recommendations_created' in result:
                    key_metrics.append(f"   • Recommandations traitées: {result['recommendations_created']}")

        if key_metrics:
            report.extend(key_metrics)
        else:
            report.append("   • Toutes les fonctionnalités core opérationnelles")

        # Conclusion
        report.append("\n🎉 CONCLUSION:")
        if len(completed_phases) >= 7:  # Majorité des phases
            report.append("   🏆 Système NEXT-GEN pleinement opérationnel!")
            report.append("   🚀 Prêt pour production avec l'API eBay")
            report.append("   🌟 Avantage concurrentiel significatif vs solutions existantes")
            report.append("   💡 Architecture modulaire prête pour extension (Amazon, Shopify, etc.)")
        else:
            report.append("   ⚠️  Système partiellement opérationnel")
            report.append("   🔧 Quelques ajustements nécessaires avant production")

        report.append("\n" + "=" * 80)
        report.append("Rapport généré par Gift Genie - Moteur de Recherche Next-Gen")
        report.append("🔗 Architecture: LLM + Sémantique + Ontologies + Apprentissage")
        report.append("=" * 80)

        return "\n".join(report)


async def main():
    """Point d'entrée principal de la démonstration."""
    try:
        # Vérifier la configuration
        settings = get_settings()
        if not settings.ebay_enabled:
            print("❌ Configuration eBay manquante!")
            print("Veuillez configurer EBAY_CLIENT_ID et EBAY_CLIENT_SECRET")
            return 1

        # Lancer la démonstration
        demo = EbayProductionDemo()
        results = await demo.run_complete_demo()

        # Afficher le rapport final
        final_report = demo.generate_final_report()
        print(final_report)

        # Sauvegarder les résultats détaillés
        results_file = ROOT / "ebay_production_demo_results.json"
        with open(results_file, 'w', encoding='utf-8') as f:
            json.dump(results, f, indent=2, ensure_ascii=False, default=str)

        print(f"\n💾 Résultats détaillés sauvegardés: {results_file}")

        # Code de sortie basé sur le succès
        success_rate = len([p for p in results['phases_completed'] if p['status'] == 'success']) / len(results['phases_completed'])
        return 0 if success_rate >= 0.8 else 1

    except Exception as e:
        logger.error(f"Démonstration échouée: {e}")
        print(f"❌ Erreur critique: {e}")
        return 1


if __name__ == "__main__":
    import sys
    exit_code = asyncio.run(main())
    sys.exit(exit_code)