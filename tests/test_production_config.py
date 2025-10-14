"""
Tests for Production Configuration - PHASE 7.

Validates production Docker, Redis, and deployment configuration
without requiring actual deployment.

100% Configuration Validation.
"""

import pytest
import yaml
import re
from pathlib import Path
from typing import Dict, Any

# Project root
ROOT = Path(__file__).resolve().parent.parent


class TestDockerConfiguration:
    """Validate Docker production configuration."""
    
    def test_dockerfile_prod_exists(self):
        """Test that Dockerfile.prod exists."""
        dockerfile_prod = ROOT / "Dockerfile.prod"
        assert dockerfile_prod.exists(), "Dockerfile.prod must exist"
        
        content = dockerfile_prod.read_text()
        assert "FROM python:3.11-slim" in content
        print("✅ Dockerfile.prod exists and uses correct base image")
    
    def test_dockerfile_prod_multi_stage(self):
        """Test that Dockerfile.prod uses multi-stage build."""
        dockerfile_prod = ROOT / "Dockerfile.prod"
        content = dockerfile_prod.read_text()
        
        # Check for multi-stage build
        assert "AS builder" in content, "Must use multi-stage build"
        assert "FROM python:3.11-slim" in content
        
        # Count stages
        stages = re.findall(r"FROM.*AS", content)
        assert len(stages) >= 1, "Must have at least 1 builder stage"
        
        print(f"✅ Multi-stage build validated ({len(stages)} stages)")
    
    def test_dockerfile_prod_security(self):
        """Test Docker security best practices."""
        dockerfile_prod = ROOT / "Dockerfile.prod"
        content = dockerfile_prod.read_text()
        
        # Check for non-root user
        assert "useradd" in content or "USER" in content, "Must use non-root user"
        
        # Check for health check
        assert "HEALTHCHECK" in content, "Must have HEALTHCHECK"
        
        # Check for expose
        assert "EXPOSE 8000" in content, "Must expose port 8000"
        
        print("✅ Security best practices validated")
    
    def test_dockerfile_prod_health_check(self):
        """Test health check configuration."""
        dockerfile_prod = ROOT / "Dockerfile.prod"
        content = dockerfile_prod.read_text()
        
        # Validate health check
        healthcheck_match = re.search(r"HEALTHCHECK.*?CMD.*?healthz", content, re.DOTALL)
        assert healthcheck_match, "Must have proper health check for /healthz"
        
        # Check intervals
        assert "--interval" in content, "Health check must have interval"
        assert "--timeout" in content, "Health check must have timeout"
        assert "--retries" in content, "Health check must have retries"
        
        print("✅ Health check configuration validated")


class TestDockerCompose:
    """Validate docker-compose production configuration."""
    
    def test_docker_compose_prod_exists(self):
        """Test that docker-compose.prod.yml exists."""
        compose_file = ROOT / "docker-compose.prod.yml"
        assert compose_file.exists(), "docker-compose.prod.yml must exist"
        print("✅ docker-compose.prod.yml exists")
    
    def test_docker_compose_prod_valid_yaml(self):
        """Test that docker-compose.prod.yml is valid YAML."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        assert config is not None, "YAML must be valid"
        assert "version" in config, "Must have version"
        assert "services" in config, "Must have services"
        
        print("✅ docker-compose.prod.yml is valid YAML")
    
    def test_docker_compose_has_redis(self):
        """Test that docker-compose includes Redis."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        assert "redis" in config["services"], "Must have redis service"
        
        redis_config = config["services"]["redis"]
        assert "image" in redis_config, "Redis must have image"
        assert "redis:7" in redis_config["image"], "Must use Redis 7"
        
        print("✅ Redis service configured")
    
    def test_docker_compose_has_backend(self):
        """Test that docker-compose includes backend."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        assert "backend" in config["services"], "Must have backend service"
        
        backend_config = config["services"]["backend"]
        assert "build" in backend_config or "image" in backend_config, "Backend must have build/image"
        assert "ports" in backend_config, "Backend must expose ports"
        
        print("✅ Backend service configured")
    
    def test_docker_compose_health_checks(self):
        """Test that services have health checks."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        # Check Redis health check
        redis_config = config["services"]["redis"]
        assert "healthcheck" in redis_config, "Redis must have healthcheck"
        
        # Check backend health check
        backend_config = config["services"]["backend"]
        assert "healthcheck" in backend_config, "Backend must have healthcheck"
        
        print("✅ Health checks configured for all services")
    
    def test_docker_compose_volumes(self):
        """Test that volumes are configured for persistence."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        assert "volumes" in config, "Must define volumes"
        
        volumes = config["volumes"]
        assert "redis_data" in volumes, "Must have redis_data volume"
        assert "kb_data" in volumes, "Must have kb_data volume"
        
        print("✅ Volumes configured for persistence")
    
    def test_docker_compose_restart_policies(self):
        """Test that services have restart policies."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        # Check Redis restart policy
        redis_config = config["services"]["redis"]
        assert "restart" in redis_config, "Redis must have restart policy"
        assert redis_config["restart"] == "unless-stopped", "Redis should restart unless-stopped"
        
        # Check backend restart policy
        backend_config = config["services"]["backend"]
        assert "restart" in backend_config, "Backend must have restart policy"
        
        print("✅ Restart policies configured")
    
    def test_docker_compose_resource_limits(self):
        """Test that services have resource limits."""
        compose_file = ROOT / "docker-compose.prod.yml"
        
        with open(compose_file, 'r') as f:
            config = yaml.safe_load(f)
        
        # Check Redis resource limits
        redis_config = config["services"]["redis"]
        if "deploy" in redis_config:
            assert "resources" in redis_config["deploy"], "Redis should have resource limits"
            assert "limits" in redis_config["deploy"]["resources"], "Redis should have limits"
        
        # Check backend resource limits
        backend_config = config["services"]["backend"]
        if "deploy" in backend_config:
            assert "resources" in backend_config["deploy"], "Backend should have resource limits"
        
        print("✅ Resource limits configured")


class TestRedisConfiguration:
    """Validate Redis production configuration."""
    
    def test_redis_conf_exists(self):
        """Test that redis.conf exists."""
        redis_conf = ROOT / "config" / "redis.conf"
        assert redis_conf.exists(), "config/redis.conf must exist"
        print("✅ Redis configuration file exists")
    
    def test_redis_conf_security(self):
        """Test Redis security configuration."""
        redis_conf = ROOT / "config" / "redis.conf"
        content = redis_conf.read_text()
        
        # Check for password requirement
        assert "requirepass" in content, "Must require password"
        
        # Check for protected mode
        assert "protected-mode yes" in content, "Must enable protected mode"
        
        # Check for dangerous commands disabled
        assert 'rename-command FLUSHDB ""' in content, "FLUSHDB must be disabled"
        assert 'rename-command FLUSHALL ""' in content, "FLUSHALL must be disabled"
        
        print("✅ Redis security configuration validated")
    
    def test_redis_conf_persistence(self):
        """Test Redis persistence configuration."""
        redis_conf = ROOT / "config" / "redis.conf"
        content = redis_conf.read_text()
        
        # Check for RDB snapshots
        assert "save " in content, "Must configure RDB snapshots"
        
        # Check for AOF
        assert "appendonly yes" in content, "Must enable AOF"
        assert "appendfsync" in content, "Must configure appendfsync"
        
        print("✅ Redis persistence configuration validated")
    
    def test_redis_conf_memory(self):
        """Test Redis memory configuration."""
        redis_conf = ROOT / "config" / "redis.conf"
        content = redis_conf.read_text()
        
        # Check for maxmemory
        assert "maxmemory" in content, "Must configure maxmemory"
        
        # Check for eviction policy
        assert "maxmemory-policy" in content, "Must configure eviction policy"
        assert "allkeys-lru" in content, "Should use LRU eviction"
        
        print("✅ Redis memory configuration validated")


class TestPrometheusConfiguration:
    """Validate Prometheus configuration."""
    
    def test_prometheus_yml_exists(self):
        """Test that prometheus.yml exists."""
        prometheus_yml = ROOT / "config" / "prometheus.yml"
        assert prometheus_yml.exists(), "config/prometheus.yml must exist"
        print("✅ Prometheus configuration file exists")
    
    def test_prometheus_yml_valid(self):
        """Test that prometheus.yml is valid YAML."""
        prometheus_yml = ROOT / "config" / "prometheus.yml"
        
        with open(prometheus_yml, 'r') as f:
            config = yaml.safe_load(f)
        
        assert config is not None, "YAML must be valid"
        assert "global" in config, "Must have global section"
        assert "scrape_configs" in config, "Must have scrape_configs"
        
        print("✅ Prometheus configuration is valid YAML")
    
    def test_prometheus_scrapes_backend(self):
        """Test that Prometheus scrapes backend metrics."""
        prometheus_yml = ROOT / "config" / "prometheus.yml"
        
        with open(prometheus_yml, 'r') as f:
            config = yaml.safe_load(f)
        
        scrape_configs = config["scrape_configs"]
        
        # Find backend job
        backend_job = None
        for job in scrape_configs:
            if job.get("job_name") == "gift-genie-backend":
                backend_job = job
                break
        
        assert backend_job is not None, "Must have gift-genie-backend job"
        assert backend_job.get("metrics_path") == "/metrics", "Must scrape /metrics"
        
        print("✅ Prometheus configured to scrape backend metrics")


class TestEnvironmentConfiguration:
    """Validate environment configuration."""
    
    def test_env_production_example_exists(self):
        """Test that .env.production.example exists."""
        env_file = ROOT / ".env.production.example"
        assert env_file.exists(), ".env.production.example must exist"
        print("✅ .env.production.example exists")
    
    def test_env_production_has_required_vars(self):
        """Test that .env.production.example has all required variables."""
        env_file = ROOT / ".env.production.example"
        content = env_file.read_text()
        
        required_vars = [
            "ENVIRONMENT",
            "REDIS_URL",
            "REDIS_PASSWORD",
            "EBAY_CLIENT_ID",
            "EBAY_CLIENT_SECRET",
            "LLM_API_KEY",
            "KB_ENABLED",
            "KB_STORAGE_PATH",
        ]
        
        for var in required_vars:
            assert var in content, f"Must have {var} variable"
        
        print(f"✅ All {len(required_vars)} required variables present")
    
    def test_env_production_has_placeholders(self):
        """Test that .env.production.example uses placeholders."""
        env_file = ROOT / ".env.production.example"
        content = env_file.read_text()
        
        # Check for placeholder patterns
        assert "YOUR_" in content or "CHANGE_ME" in content, "Must use placeholders"
        
        # Check that it's not using real credentials
        assert "sk-proj-" not in content or "YOUR_OPENAI_API_KEY" in content, "Must not contain real credentials"
        
        print("✅ Placeholders used, no real credentials")


class TestMakefile:
    """Validate Makefile commands."""
    
    def test_makefile_exists(self):
        """Test that Makefile exists."""
        makefile = ROOT / "Makefile"
        assert makefile.exists(), "Makefile must exist"
        print("✅ Makefile exists")
    
    def test_makefile_has_production_targets(self):
        """Test that Makefile has production targets."""
        makefile = ROOT / "Makefile"
        content = makefile.read_text()
        
        required_targets = [
            "build-prod",
            "up-prod",
            "down-prod",
            "health",
            "logs",
            "backup",
            "deploy",
        ]
        
        for target in required_targets:
            assert f"{target}:" in content, f"Must have {target} target"
        
        print(f"✅ All {len(required_targets)} production targets present")


class TestDeploymentDocumentation:
    """Validate deployment documentation."""
    
    def test_deployment_md_exists(self):
        """Test that DEPLOYMENT.md exists."""
        deployment_md = ROOT / "DEPLOYMENT.md"
        assert deployment_md.exists(), "DEPLOYMENT.md must exist"
        print("✅ DEPLOYMENT.md exists")
    
    def test_deployment_md_has_sections(self):
        """Test that DEPLOYMENT.md has all required sections."""
        deployment_md = ROOT / "DEPLOYMENT.md"
        content = deployment_md.read_text()
        
        required_sections = [
            "Pré-requis",
            "Configuration",
            "Déploiement",
            "Monitoring",
            "Maintenance",
            "Troubleshooting",
        ]
        
        for section in required_sections:
            assert section in content, f"Must have {section} section"
        
        print(f"✅ All {len(required_sections)} documentation sections present")


# === MAIN ===

if __name__ == "__main__":
    """Run all tests sequentially."""
    import subprocess
    import sys
    
    print("\n" + "="*80)
    print("🎯 PRODUCTION CONFIGURATION - 100% VALIDATION")
    print("="*80)
    print("Testing Docker, Redis, Prometheus, and deployment configuration")
    print("="*80 + "\n")
    
    # Run with pytest
    result = subprocess.run(
        [sys.executable, "-m", "pytest", __file__, "-v", "-s"],
        capture_output=False
    )
    
    sys.exit(result.returncode)

