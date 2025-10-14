#!/usr/bin/env python3
"""
Gift Genie Benchmark Runner Script

Run automated benchmarks comparing eBay Default vs Gift Genie Intelligence.

Usage:
    python tools/run_benchmark.py [--config CONFIG_FILE]
    
Example:
    python tools/run_benchmark.py
    python tools/run_benchmark.py --config benchmarks/config/custom.json
"""

import asyncio
import sys
from pathlib import Path
import argparse
import logging

# Add backend to path
BACKEND_DIR = Path(__file__).parent.parent / "curateur-cadeaux" / "backend"
sys.path.insert(0, str(BACKEND_DIR))

from app.benchmarks.benchmark_runner import (
    BenchmarkRunner,
    BenchmarkConfig,
    get_default_test_queries
)

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)


def parse_args():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(description="Run Gift Genie benchmarks")
    parser.add_argument(
        '--config',
        type=str,
        help='Path to benchmark configuration file (JSON)',
        default=None
    )
    parser.add_argument(
        '--output-dir',
        type=str,
        help='Output directory for results',
        default='benchmarks/results'
    )
    parser.add_argument(
        '--parallel',
        type=int,
        help='Number of parallel queries',
        default=1
    )
    parser.add_argument(
        '--max-results',
        type=int,
        help='Maximum results per query',
        default=20
    )
    return parser.parse_args()


async def main():
    """Main benchmark execution."""
    args = parse_args()
    
    logger.info("=" * 80)
    logger.info("🎁 GIFT GENIE BENCHMARK RUNNER")
    logger.info("=" * 80)
    logger.info("")
    
    # Create configuration
    config = BenchmarkConfig(
        test_queries=get_default_test_queries(),
        max_results_per_query=args.max_results,
        parallel_queries=args.parallel,
        output_dir=Path(args.output_dir)
    )
    
    logger.info(f"Configuration:")
    logger.info(f"  - Test queries: {len(config.test_queries)}")
    logger.info(f"  - Max results per query: {config.max_results_per_query}")
    logger.info(f"  - Parallel queries: {config.parallel_queries}")
    logger.info(f"  - Output directory: {config.output_dir}")
    logger.info("")
    
    # Create runner
    runner = BenchmarkRunner(config)
    
    # Run benchmark
    logger.info("🚀 Starting benchmark execution...")
    logger.info("")
    
    try:
        report = await runner.run_benchmark()
        
        # Print summary
        logger.info("")
        logger.info("=" * 80)
        logger.info("📊 BENCHMARK SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Benchmark ID: {report.benchmark_id}")
        logger.info(f"Duration: {report.total_duration_seconds:.2f}s")
        logger.info("")
        logger.info(f"Total Queries: {report.total_queries}")
        logger.info(f"  ✓ Gift Genie Wins: {report.genie_wins} ({report.genie_wins/report.total_queries*100:.1f}%)")
        logger.info(f"  ✗ eBay Default Wins: {report.ebay_wins} ({report.ebay_wins/report.total_queries*100:.1f}%)")
        logger.info(f"  ➡ Ties: {report.ties} ({report.ties/report.total_queries*100:.1f}%)")
        logger.info("")
        logger.info(f"Average Improvement: {report.avg_improvement:+.1f}%")
        logger.info("")
        logger.info("Average Metrics:")
        logger.info(f"  eBay Response Time: {report.ebay_avg_metrics.get('ebay_response_time_ms', 0):.0f}ms")
        logger.info(f"  Genie Response Time: {report.genie_avg_metrics.get('genie_response_time_ms', 0):.0f}ms")
        logger.info(f"  eBay Relevance: {report.ebay_avg_metrics.get('ebay_avg_relevance', 0):.3f}")
        logger.info(f"  Genie Relevance: {report.genie_avg_metrics.get('genie_avg_relevance', 0):.3f}")
        logger.info("")
        logger.info("=" * 80)
        logger.info("✅ Benchmark completed successfully!")
        logger.info(f"📁 Report saved to: {config.output_dir}/benchmark_{report.benchmark_id}.json")
        logger.info("=" * 80)
        
        return 0
    
    except Exception as e:
        logger.error(f"❌ Benchmark failed: {e}", exc_info=True)
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
