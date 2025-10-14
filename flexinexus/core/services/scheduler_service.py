"""
Scheduler Service - Extraited from main.py for better modularity.

This service handles all background tasks and scheduled jobs.
Production-ready with proper error handling and monitoring.
"""

from __future__ import annotations

import logging
import threading
import queue
from pathlib import Path
from typing import Optional

from ..core.exceptions import (
    SchedulerError,
    JobExecutionError,
    JobConfigurationError,
    CacheTimeoutError,
    handle_errors
)

logger = logging.getLogger("app.services.scheduler")


class SchedulerService:
    """
    Production-ready scheduler service for background tasks.

    Features:
    - Weekly ontology rebuilds
    - Incremental preheat jobs
    - Prometheus metrics integration
    - Graceful error handling
    - Clean shutdown support
    """

    def __init__(self, settings):
        self.settings = settings
        self.scheduler: Optional[object] = None
        self._prometheus_counters = self._init_prometheus_counters()

    def _init_prometheus_counters(self):
        """Initialize Prometheus counters if available."""
        try:
            from prometheus_client import Counter
            return {
                "concepts": Counter(
                    "giftgenie_preheat_incremental_concepts_total",
                    "Number of concepts preheated by incremental job",
                    labelnames=("platform",),
                ),
                "items": Counter(
                    "giftgenie_preheat_incremental_items_total",
                    "Number of items stored by incremental job",
                    labelnames=("platform",),
                )
            }
        except ImportError:
            logger.debug("Prometheus counters not available for scheduler")
            return {"concepts": None, "items": None}

    def start(self) -> bool:
        """
        Start the scheduler if admin is enabled.

        Returns:
            bool: True if scheduler started successfully, False otherwise
        """
        if not self.settings.enable_admin:
            logger.info("Admin disabled, scheduler not started")
            return False

        try:
            from apscheduler.schedulers.asyncio import AsyncIOScheduler
            from apscheduler.triggers.cron import CronTrigger

            self.scheduler = AsyncIOScheduler()

            # Weekly ontology rebuild job
            self.scheduler.add_job(
                self._weekly_build_job,
                "cron",
                day_of_week="sun",
                hour=3,
                minute=0,
                id="weekly_ontology_rebuild"
            )

            # Incremental preheat job
            self.scheduler.add_job(
                self._preheat_incremental_job,
                "cron",
                **self._parse_cron_expression(self.settings.preheat_cron),
                id="preheat_incremental"
            )

            self.scheduler.start()
            logger.info("Scheduler started successfully with %d jobs", len(self.scheduler.get_jobs()))
            return True

        except ImportError as e:
            logger.error("Scheduler dependencies not available: %s", e)
            return False
        except (JobConfigurationError, ValueError) as e:
            logger.error("Scheduler configuration error: %s", e)
            return False
        except Exception as e:
            logger.error("Unexpected scheduler startup error: %s", e)
            raise SchedulerError(f"Failed to start scheduler: {e}") from e

    def stop(self):
        """Stop the scheduler gracefully."""
        if self.scheduler:
            try:
                self.scheduler.shutdown(wait=True)
                logger.info("Scheduler stopped successfully")
            except (RuntimeError, OSError) as e:
                logger.error("Error stopping scheduler: %s", e)
                raise SchedulerError(f"Failed to stop scheduler gracefully: {e}") from e

    def _weekly_build_job(self):
        """Weekly job to rebuild eBay ontology."""
        try:
            from ..tools.build_ontologies_auto import BuilderConfig, build_for_ebay

            out_dir = "ontology/ebay/v0.1"
            config = BuilderConfig(
                platform="ebay",
                out_dir=Path(out_dir),
                max_concepts=200,
                coverage_target=0.6
            )

            logger.info("Starting weekly ontology rebuild for eBay")
            build_for_ebay(config)
            logger.info("Weekly ontology rebuild completed successfully")

        except Exception as exc:
            logger.error("Weekly build failed: %s", exc)

    def _preheat_incremental_job(self):
        """Incremental preheat job with timeout safety."""
        try:
            configured_concepts = self.settings.preheat_concepts or []
            hot_concepts = self._get_hot_concepts_safe()

            # Combine configured and hot concepts
            all_concepts = list(set(configured_concepts + hot_concepts))

            if all_concepts:
                self._execute_preheat(all_concepts)

                # Update Prometheus metrics
                if self._prometheus_counters["concepts"]:
                    self._prometheus_counters["concepts"].labels("ebay").inc(len(all_concepts))

                logger.info("Preheat incremental completed: %d concepts", len(all_concepts))
            else:
                logger.debug("No concepts to preheat")

        except Exception as exc:
            logger.error("Preheat incremental failed: %s", exc)

    def _get_hot_concepts_safe(self) -> list[str]:
        """Get hot concepts from Redis with timeout safety."""
        try:
            from ..utils.redis_cache import cache_smembers

            result_queue = queue.Queue()

            def get_concepts():
                try:
                    hot = list(cache_smembers("hot:concepts:ebay"))
                    result_queue.put(("success", hot))
                except Exception as e:
                    result_queue.put(("error", str(e)))

            thread = threading.Thread(target=get_concepts)
            thread.daemon = True
            thread.start()
            thread.join(timeout=5.0)  # 5 second timeout

            if not result_queue.empty():
                status, data = result_queue.get_nowait()
                if status == "success":
                    return data
                else:
                    logger.warning("Failed to get hot concepts: %s", data)
            else:
                logger.warning("Timeout getting hot concepts from Redis")

        except Exception as e:
            logger.error("Error in get_hot_concepts_safe: %s", e)

        return []

    def _execute_preheat(self, concepts: list[str]):
        """Execute preheat for given concepts."""
        try:
            from ..admin.preheat import preheat_ebay
            from ..services.ontology import map_slots_to_queries
            from ..models.slots import SlotResponse

            items_count = 0

            for concept in concepts[:self.settings.preheat_top_n]:
                try:
                    # Create slot for concept
                    slot = SlotResponse(
                        relation="autre",
                        interests=[concept],
                        budget=None,
                        age_range=None,
                        gender=None,
                        occasion=None
                    )

                    # Map to queries and preheat
                    mapped = map_slots_to_queries(slot, "ebay", concept)
                    if mapped:
                        preheat_items = preheat_ebay(mapped, self.settings.preheat_top_n)
                        items_count += len(preheat_items)

                except Exception as e:
                    logger.warning("Failed to preheat concept '%s': %s", concept, e)
                    continue

            # Update items counter
            if self._prometheus_counters["items"]:
                self._prometheus_counters["items"].labels("ebay").inc(items_count)

            logger.info("Preheated %d items for %d concepts", items_count, len(concepts))

        except Exception as e:
            logger.error("Error in execute_preheat: %s", e)

    def _parse_cron_expression(self, cron_expr: str) -> dict:
        """Parse cron expression into APScheduler kwargs."""
        try:
            # Default: "0 * * * *" (every hour)
            parts = cron_expr.split()
            if len(parts) != 5:
                logger.warning("Invalid cron expression '%s', using default", cron_expr)
                return {"minute": 0}

            minute, hour, day, month, day_of_week = parts

            kwargs = {}
            if minute != "*":
                kwargs["minute"] = int(minute)
            if hour != "*":
                kwargs["hour"] = int(hour)
            if day != "*":
                kwargs["day"] = int(day)
            if month != "*":
                kwargs["month"] = int(month)
            if day_of_week != "*":
                kwargs["day_of_week"] = int(day_of_week)

            return kwargs

        except Exception as e:
            logger.error("Error parsing cron expression '%s': %s", cron_expr, e)
            return {"minute": 0}  # Fallback to every hour

    def get_status(self) -> dict:
        """Get scheduler status and job information."""
        if not self.scheduler:
            return {"status": "not_started", "jobs": []}

        try:
            jobs = []
            for job in self.scheduler.get_jobs():
                jobs.append({
                    "id": job.id,
                    "name": job.name or job.id,
                    "next_run": job.next_run_time.isoformat() if job.next_run_time else None,
                    "trigger": str(job.trigger)
                })

            return {
                "status": "running" if self.scheduler.running else "stopped",
                "jobs": jobs,
                "job_count": len(jobs)
            }

        except Exception as e:
            logger.error("Error getting scheduler status: %s", e)
            return {"status": "error", "error": str(e)}


# Global instance
_scheduler_service: Optional[SchedulerService] = None


def get_scheduler_service(settings=None) -> SchedulerService:
    """Get or create the global scheduler service instance."""
    global _scheduler_service
    if _scheduler_service is None:
        if settings is None:
            from ..config import get_settings
            settings = get_settings()
        _scheduler_service = SchedulerService(settings)
    return _scheduler_service


def start_scheduler(settings) -> bool:
    """Start the scheduler service."""
    service = get_scheduler_service(settings)
    return service.start()


def stop_scheduler():
    """Stop the scheduler service."""
    global _scheduler_service
    if _scheduler_service:
        _scheduler_service.stop()
        _scheduler_service = None


__all__ = ["SchedulerService", "get_scheduler_service", "start_scheduler", "stop_scheduler"]