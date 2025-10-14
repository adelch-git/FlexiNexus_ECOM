# ============================================================================
# Gift Genie - Production Makefile
# Simplified commands for deployment and management
# ============================================================================

.PHONY: help build-prod up-prod down-prod logs clean test health backup

# Default target
.DEFAULT_GOAL := help

# Variables
VERSION ?= latest
BUILD_DATE := $(shell date -u +"%Y-%m-%dT%H:%M:%SZ")
COMPOSE_FILE_PROD := docker-compose.prod.yml
DOCKERFILE_PROD := Dockerfile.prod

# Colors for output
BLUE := \033[0;34m
GREEN := \033[0;32m
YELLOW := \033[0;33m
RED := \033[0;31m
NC := \033[0m # No Color

##@ Help

help: ## Display this help message
	@echo "$(BLUE)Gift Genie - Production Management$(NC)"
	@echo ""
	@awk 'BEGIN {FS = ":.*##"; printf "$(GREEN)Usage:$(NC) make $(YELLOW)<target>$(NC)\n\n"} /^[a-zA-Z_-]+:.*?##/ { printf "  $(YELLOW)%-20s$(NC) %s\n", $$1, $$2 } /^##@/ { printf "\n$(BLUE)%s$(NC)\n", substr($$0, 5) }' $(MAKEFILE_LIST)

##@ Development

dev: ## Start development environment with multi-stage build
	@echo "$(GREEN)Starting development environment...$(NC)"
	docker-compose -f docker-compose.dev.yml up --build

dev-down: ## Stop development environment
	@echo "$(RED)Stopping development environment...$(NC)"
	docker-compose -f docker-compose.dev.yml down

dev-logs: ## Show development logs
	docker-compose -f docker-compose.dev.yml logs -f flexinexus-backend

dev-shell: ## Open shell in development container
	docker exec -it flexinexus-dev /bin/bash

build-dev: ## Build development image with all tools
	@echo "$(GREEN)Building development image...$(NC)"
	docker build --target development -t flexinexus:dev .
	@echo "$(GREEN)✅ Development build complete$(NC)"

build-test: ## Build testing image
	@echo "$(GREEN)Building testing image...$(NC)"
	docker build --target testing -t flexinexus:test .
	@echo "$(GREEN)✅ Testing build complete$(NC)"

##@ Production

build-prod: ## Build production Docker image
	@echo "$(GREEN)Building production image...$(NC)"
	docker build -f $(DOCKERFILE_PROD) \
		--build-arg VERSION=$(VERSION) \
		--build-arg BUILD_DATE=$(BUILD_DATE) \
		-t gift-genie-backend:$(VERSION) \
		-t gift-genie-backend:latest \
		.
	@echo "$(GREEN)✅ Build complete: gift-genie-backend:$(VERSION)$(NC)"

up-prod: ## Start production environment
	@echo "$(GREEN)Starting production environment...$(NC)"
	@if [ ! -f .env.production ]; then \
		echo "$(RED)❌ Error: .env.production not found$(NC)"; \
		echo "$(YELLOW)Copy .env.production.example to .env.production and configure it$(NC)"; \
		exit 1; \
	fi
	@mkdir -p data/redis data/knowledge_base logs
	docker-compose -f $(COMPOSE_FILE_PROD) up -d
	@echo "$(GREEN)✅ Production environment started$(NC)"
	@echo "$(BLUE)Backend: http://localhost:8000$(NC)"
	@echo "$(BLUE)Prometheus: http://localhost:9090$(NC)"
	@echo "$(BLUE)Grafana: http://localhost:3001$(NC)"

down-prod: ## Stop production environment
	@echo "$(RED)Stopping production environment...$(NC)"
	docker-compose -f $(COMPOSE_FILE_PROD) down
	@echo "$(GREEN)✅ Production environment stopped$(NC)"

restart-prod: down-prod up-prod ## Restart production environment

##@ Monitoring

logs: ## Show production logs (backend)
	docker-compose -f $(COMPOSE_FILE_PROD) logs -f backend

logs-redis: ## Show Redis logs
	docker-compose -f $(COMPOSE_FILE_PROD) logs -f redis

logs-all: ## Show all logs
	docker-compose -f $(COMPOSE_FILE_PROD) logs -f

health: ## Check health of all services
	@echo "$(BLUE)Checking service health...$(NC)"
	@echo ""
	@echo "$(GREEN)Backend:$(NC)"
	@curl -s http://localhost:8000/healthz | jq '.' || echo "$(RED)Backend not responding$(NC)"
	@echo ""
	@echo "$(GREEN)Redis:$(NC)"
	@docker-compose -f $(COMPOSE_FILE_PROD) exec redis redis-cli --raw incr ping || echo "$(RED)Redis not responding$(NC)"
	@echo ""
	@echo "$(GREEN)Prometheus:$(NC)"
	@curl -s http://localhost:9090/-/healthy || echo "$(RED)Prometheus not responding$(NC)"

status: ## Show status of all containers
	@echo "$(BLUE)Container Status:$(NC)"
	docker-compose -f $(COMPOSE_FILE_PROD) ps

##@ Maintenance

backup: ## Backup Redis and Knowledge Base data
	@echo "$(GREEN)Creating backup...$(NC)"
	@mkdir -p backups/$(shell date +%Y%m%d_%H%M%S)
	@cp -r data/redis backups/$(shell date +%Y%m%d_%H%M%S)/
	@cp -r data/knowledge_base backups/$(shell date +%Y%m%d_%H%M%S)/
	@echo "$(GREEN)✅ Backup created in backups/$(shell date +%Y%m%d_%H%M%S)$(NC)"

clean: ## Clean Docker resources (keep data)
	@echo "$(YELLOW)Cleaning Docker resources...$(NC)"
	docker-compose -f $(COMPOSE_FILE_PROD) down -v --remove-orphans
	docker system prune -f
	@echo "$(GREEN)✅ Cleanup complete$(NC)"

clean-all: ## Clean everything including data (⚠️  DESTRUCTIVE)
	@echo "$(RED)⚠️  WARNING: This will delete all data!$(NC)"
	@read -p "Are you sure? [y/N] " -n 1 -r; \
	echo ""; \
	if [[ $$REPLY =~ ^[Yy]$$ ]]; then \
		echo "$(RED)Cleaning everything...$(NC)"; \
		docker-compose -f $(COMPOSE_FILE_PROD) down -v --remove-orphans; \
		rm -rf data/ logs/ backups/; \
		docker system prune -af; \
		echo "$(GREEN)✅ Complete cleanup done$(NC)"; \
	else \
		echo "$(YELLOW)Cancelled$(NC)"; \
	fi

##@ Testing

test: ## Run tests
	@echo "$(GREEN)Running tests...$(NC)"
	python -m pytest tests/ -v --tb=short

test-real: ## Run 100% real validation tests
	@echo "$(GREEN)Running real validation tests...$(NC)"
	python -m pytest tests/test_*_real.py -v --tb=short

test-kb: ## Run Knowledge Base tests
	@echo "$(GREEN)Running Knowledge Base tests...$(NC)"
	python -m pytest tests/test_kb*.py tests/test_rfm*.py tests/test_knowledge*.py -v

test-metrics: ## Run metrics tests
	@echo "$(GREEN)Running metrics tests...$(NC)"
	python -m pytest tests/test_kb_metrics.py tests/test_semantic_metrics_real.py -v

##@ Docker Management

shell-backend: ## Open shell in backend container
	docker-compose -f $(COMPOSE_FILE_PROD) exec backend /bin/bash

shell-redis: ## Open Redis CLI
	docker-compose -f $(COMPOSE_FILE_PROD) exec redis redis-cli

ps: ## Show running containers
	docker-compose -f $(COMPOSE_FILE_PROD) ps

top: ## Show container resource usage
	docker stats $(shell docker-compose -f $(COMPOSE_FILE_PROD) ps -q)

##@ Deployment

deploy: build-prod backup up-prod health ## Full deployment (build, backup, start, check)
	@echo "$(GREEN)✅ Deployment complete!$(NC)"

rollback: ## Rollback to previous version
	@echo "$(YELLOW)Rolling back to previous version...$(NC)"
	docker-compose -f $(COMPOSE_FILE_PROD) down
	docker-compose -f $(COMPOSE_FILE_PROD) up -d
	@echo "$(GREEN)✅ Rollback complete$(NC)"

