# FlexiNexus Kubernetes Deployment

This directory contains production-ready Kubernetes manifests for deploying FlexiNexus using both raw Kubernetes manifests and Helm charts.

## 🚀 Quick Start

### Prerequisites

- Kubernetes cluster (1.20+)
- kubectl configured
- Helm 3.x (for Helm deployment)
- NGINX Ingress Controller
- cert-manager (for TLS)

### Option 1: Raw Kubernetes Manifests with Kustomize

```bash
# Deploy to development
kubectl apply -k overlays/dev/

# Deploy to production
kubectl apply -k overlays/prod/

# Check deployment status
kubectl get pods -n flexinexus
```

### Option 2: Helm Chart

```bash
# Add FlexiNexus Helm repo (when published)
helm repo add flexinexus https://charts.flexinexus.app
helm repo update

# Or install from local chart
cd helm/flexinexus

# Install with default values
helm install flexinexus . -n flexinexus --create-namespace

# Install with custom values
helm install flexinexus . -n flexinexus --create-namespace -f values-prod.yaml

# Upgrade deployment
helm upgrade flexinexus . -n flexinexus

# Check status
helm status flexinexus -n flexinexus
```

## 📁 Directory Structure

```
k8s/
├── base/                   # Base Kubernetes resources
│   ├── namespace.yaml      # Namespace and ConfigMap
│   ├── backend.yaml        # Backend deployment and service
│   ├── redis.yaml          # Redis deployment and service
│   ├── ingress.yaml        # Ingress configuration
│   ├── secrets.yaml        # Secret templates
│   └── monitoring.yaml     # HPA, PDB, NetworkPolicy
├── overlays/               # Environment-specific overlays
│   ├── dev/                # Development environment
│   ├── staging/            # Staging environment
│   └── prod/               # Production environment
└── helm/flexinexus/        # Helm chart
    ├── Chart.yaml
    ├── values.yaml
    └── templates/
```

## ⚙️ Configuration

### Required Secrets

Before deploying, create secrets with your platform credentials:

```bash
# Create secrets manually
kubectl create secret generic flexinexus-secrets \
  --from-literal=EBAY_CLIENT_ID="your-ebay-client-id" \
  --from-literal=EBAY_CLIENT_SECRET="your-ebay-secret" \
  --from-literal=SHOPIFY_SHOP_DOMAIN="your-shop.myshopify.com" \
  --from-literal=SHOPIFY_ACCESS_TOKEN="your-shopify-token" \
  --from-literal=LLM_API_KEY="your-llm-api-key" \
  -n flexinexus
```

### Environment Variables

Key configuration options:

| Variable | Description | Default |
|----------|-------------|---------|
| `ENVIRONMENT` | Deployment environment | `k8s` |
| `ENABLE_ADMIN` | Enable admin endpoints | `false` |
| `CORS_ORIGINS` | Allowed CORS origins | `https://flexinexus.app` |
| `REDIS_URL` | Redis connection URL | `redis://redis-service:6379` |
| `DEFAULT_PLATFORM` | Default API platform | `ebay` |

## 🔧 Customization

### Development Environment

```bash
# Deploy with reduced resources
kubectl apply -k overlays/dev/

# Port forward for local access
kubectl port-forward svc/dev-flexinexus-backend-service 8000:80 -n flexinexus-dev
```

### Production Environment

```bash
# Deploy with high availability
kubectl apply -k overlays/prod/

# Monitor deployment
kubectl get pods -n flexinexus -w
kubectl logs -f deployment/prod-flexinexus-backend -n flexinexus
```

### Helm Values Customization

```yaml
# values-custom.yaml
backend:
  replicaCount: 5
  resources:
    requests:
      memory: "2Gi"
      cpu: "1000m"

ingress:
  hosts:
    - host: api.yourdomain.com

secrets:
  ebayClientId: "your-client-id"
  llmApiKey: "your-api-key"
```

```bash
helm install flexinexus . -f values-custom.yaml -n flexinexus
```

## 📊 Monitoring

### Health Checks

```bash
# Check application health
kubectl exec -it deployment/flexinexus-backend -n flexinexus -- curl localhost:8000/healthz

# Check metrics
kubectl exec -it deployment/flexinexus-backend -n flexinexus -- curl localhost:8000/metrics
```

### Scaling

```bash
# Manual scaling
kubectl scale deployment flexinexus-backend --replicas=5 -n flexinexus

# Check HPA status
kubectl get hpa -n flexinexus
```

### Logs

```bash
# View backend logs
kubectl logs -f deployment/flexinexus-backend -n flexinexus

# View Redis logs
kubectl logs -f deployment/redis -n flexinexus

# Stream all logs
kubectl logs -f -l app.kubernetes.io/part-of=flexinexus-platform -n flexinexus
```

## 🔒 Security

### Network Policies

Network policies are enabled by default to restrict pod-to-pod communication:

- Backend pods can only communicate with Redis
- Redis is isolated from external traffic
- Ingress traffic is allowed only through NGINX

### Pod Security

- All pods run as non-root users
- ReadOnlyRootFilesystem where possible
- Security contexts enforce principle of least privilege

### TLS/SSL

- Automatic TLS certificate provisioning via cert-manager
- HTTPS enforcement at ingress level
- Secure headers enabled

## 🚨 Troubleshooting

### Common Issues

1. **Pods not starting**
   ```bash
   kubectl describe pod <pod-name> -n flexinexus
   kubectl logs <pod-name> -n flexinexus
   ```

2. **Ingress not working**
   ```bash
   kubectl describe ingress flexinexus-ingress -n flexinexus
   kubectl get certificaterequest -n flexinexus
   ```

3. **Redis connection issues**
   ```bash
   kubectl exec -it deployment/redis -n flexinexus -- redis-cli ping
   ```

4. **Resource constraints**
   ```bash
   kubectl top pods -n flexinexus
   kubectl describe node
   ```

### Debug Commands

```bash
# Get all resources
kubectl get all -n flexinexus

# Check events
kubectl get events -n flexinexus --sort-by=.metadata.creationTimestamp

# Debug pod
kubectl exec -it <pod-name> -n flexinexus -- /bin/bash

# Check secrets
kubectl get secrets -n flexinexus
```

## 🔄 Updates and Rollbacks

### Rolling Updates

```bash
# Update image
kubectl set image deployment/flexinexus-backend backend=flexinexus:v0.3.0 -n flexinexus

# Check rollout status
kubectl rollout status deployment/flexinexus-backend -n flexinexus
```

### Rollbacks

```bash
# Check rollout history
kubectl rollout history deployment/flexinexus-backend -n flexinexus

# Rollback to previous version
kubectl rollout undo deployment/flexinexus-backend -n flexinexus

# Rollback to specific revision
kubectl rollout undo deployment/flexinexus-backend --to-revision=2 -n flexinexus
```

## 📚 Additional Resources

- [Kubernetes Documentation](https://kubernetes.io/docs/)
- [Helm Documentation](https://helm.sh/docs/)
- [NGINX Ingress Controller](https://kubernetes.github.io/ingress-nginx/)
- [cert-manager](https://cert-manager.io/docs/)
- [Kustomize](https://kustomize.io/)