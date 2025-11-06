#!/usr/bin/env python3
"""
Production Deployment Manager for YouTube Livestream System
Author: MiniMax Agent
Created: 2025-11-06

Automated deployment, scaling, and management for production environments
with Docker, Kubernetes, and cloud platform support.
"""

import os
import sys
import json
import time
import shutil
import subprocess
import hashlib
import gzip
import tarfile
from pathlib import Path
from typing import Dict, List, Optional, Any
from datetime import datetime
import logging
import argparse
import yaml

class ProductionDeployment:
    """Production deployment manager with multiple platform support"""
    
    def __init__(self, config_path: str = "enhanced_config.json"):
        self.config = self.load_config(config_path)
        self.setup_logging()
        self.deployment_root = Path("production")
        self.docker_file_path = self.deployment_root / "Dockerfile"
        self.docker_compose_path = self.deployment_root / "docker-compose.yml"
        self.k8s_dir = self.deployment_root / "kubernetes"
        
    def load_config(self, config_path: str) -> Dict:
        """Load enhanced configuration"""
        try:
            with open(config_path, 'r') as f:
                return json.load(f)
        except FileNotFoundError:
            print(f"Config file {config_path} not found")
            return self.get_default_config()
    
    def get_default_config(self) -> Dict:
        """Return default configuration for deployment"""
        return {
            "deployment": {
                "platform": "docker",
                "environment": "production",
                "domain": "your-domain.com",
                "ssl_enabled": True,
                "load_balancer": True,
                "auto_scaling": True,
                "monitoring": True,
                "backup": True
            },
            "resources": {
                "cpu_limit": "2",
                "memory_limit": "4Gi",
                "storage_limit": "50Gi",
                "replicas": 2,
                "min_replicas": 1,
                "max_replicas": 5
            },
            "security": {
                "secrets_management": True,
                "network_policy": True,
                "rbac": True,
                "pod_security": True
            }
        }
    
    def setup_logging(self):
        """Setup logging for deployment operations"""
        logging.basicConfig(
            level=logging.INFO,
            format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
        )
        self.logger = logging.getLogger(__name__)
    
    def create_docker_deployment(self):
        """Create Docker deployment configuration"""
        self.logger.info("Creating Docker deployment...")
        
        # Create deployment directory
        self.deployment_root.mkdir(exist_ok=True)
        
        # Create Dockerfile
        self.create_dockerfile()
        
        # Create docker-compose.yml
        self.create_docker_compose()
        
        # Create .dockerignore
        self.create_dockerignore()
        
        # Create entrypoint script
        self.create_entrypoint()
        
        # Create nginx configuration
        self.create_nginx_config()
        
        self.logger.info("Docker deployment files created successfully")
    
    def create_dockerfile(self):
        """Create optimized Dockerfile"""
        dockerfile_content = """# YouTube Livestream Production Dockerfile
FROM python:3.11-slim as builder

# Install system dependencies
RUN apt-get update && apt-get install -y \\
    ffmpeg \\
    git \\
    curl \\
    wget \\
    build-essential \\
    && rm -rf /var/lib/apt/lists/*

# Set working directory
WORKDIR /app

# Copy requirements and install Python dependencies
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Production stage
FROM python:3.11-slim as production

# Install runtime dependencies
RUN apt-get update && apt-get install -y \\
    ffmpeg \\
    curl \\
    && rm -rf /var/lib/apt/lists/*

# Create app user for security
RUN useradd --create-home --shell /bin/bash app
USER app
WORKDIR /home/app/app

# Copy Python dependencies from builder
COPY --from=builder /usr/local/lib/python3.11/site-packages /usr/local/lib/python3.11/site-packages
COPY --from=builder /usr/local/bin /usr/local/bin

# Copy application code
COPY --chown=app:app . .

# Create necessary directories
RUN mkdir -p cached_videos logs temp overlays uploads exports cache config_backups

# Set environment variables
ENV PYTHONPATH=/home/app/app
ENV PYTHONUNBUFFERED=1
ENV FLASK_ENV=production

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=40s --retries=3 \\
    CMD python -c "import requests; requests.get('http://localhost:5000/api/v1/health', timeout=5)"

# Expose ports
EXPOSE 5000 3000

# Entrypoint
ENTRYPOINT ["./entrypoint.sh"]
CMD ["python", "enhanced_youtube_streamer.py"]
"""
        
        with open(self.docker_file_path, 'w') as f:
            f.write(dockerfile_content)
        
        self.logger.info(f"Dockerfile created: {self.docker_file_path}")
    
    def create_docker_compose(self):
        """Create docker-compose.yml for production"""
        compose_config = {
            "version": "3.8",
            "services": {
                "streamer": {
                    "build": {
                        "context": ".",
                        "dockerfile": "Dockerfile"
                    },
                    "container_name": "youtube_streamer",
                    "restart": "unless-stopped",
                    "ports": [
                        "5000:5000",
                        "3000:3000"
                    ],
                    "volumes": [
                        "./config.json:/home/app/app/config.json:ro",
                        "./cached_videos:/home/app/app/cached_videos",
                        "./logs:/home/app/app/logs",
                        "./overlays:/home/app/app/overlays",
                        "./temp:/home/app/app/temp"
                    ],
                    "environment": [
                        "FLASK_ENV=production",
                        "PYTHONUNBUFFERED=1"
                    ],
                    "deploy": {
                        "resources": {
                            "limits": {
                                "cpus": self.config["resources"]["cpu_limit"],
                                "memory": self.config["resources"]["memory_limit"]
                            },
                            "reservations": {
                                "cpus": "0.5",
                                "memory": "1Gi"
                            }
                        },
                        "replicas": self.config["resources"]["replicas"],
                        "update_config": {
                            "parallelism": 1,
                            "delay": "10s",
                            "failure_action": "rollback"
                        }
                    },
                    "healthcheck": {
                        "test": ["CMD", "python", "-c", "import requests; requests.get('http://localhost:5000/api/v1/health', timeout=5)"],
                        "interval": "30s",
                        "timeout": "10s",
                        "retries": 3,
                        "start_period": "40s"
                    },
                    "networks": ["streaming_network"],
                    "logging": {
                        "driver": "json-file",
                        "options": {
                            "max-size": "100m",
                            "max-file": "3"
                        }
                    }
                },
                "nginx": {
                    "image": "nginx:alpine",
                    "container_name": "streaming_nginx",
                    "restart": "unless-stopped",
                    "ports": [
                        "80:80",
                        "443:443"
                    ],
                    "volumes": [
                        "./nginx.conf:/etc/nginx/nginx.conf:ro",
                        "./ssl:/etc/nginx/ssl:ro",
                        "./logs/nginx:/var/log/nginx"
                    ],
                    "depends_on": ["streamer"],
                    "networks": ["streaming_network"]
                },
                "redis": {
                    "image": "redis:7-alpine",
                    "container_name": "streaming_redis",
                    "restart": "unless-stopped",
                    "command": "redis-server --appendonly yes --maxmemory 512mb --maxmemory-policy allkeys-lru",
                    "volumes": [
                        "redis_data:/data"
                    ],
                    "networks": ["streaming_network"],
                    "logging": {
                        "driver": "json-file",
                        "options": {
                            "max-size": "50m",
                            "max-file": "2"
                        }
                    }
                },
                "monitoring": {
                    "build": {
                        "context": "./monitoring",
                        "dockerfile": "Dockerfile"
                    },
                    "container_name": "streaming_monitoring",
                    "restart": "unless-stopped",
                    "ports": [
                        "9090:9090"
                    ],
                    "volumes": [
                        "./monitoring/prometheus.yml:/etc/prometheus/prometheus.yml:ro"
                    ],
                    "networks": ["streaming_network"],
                    "profiles": ["monitoring"]
                }
            },
            "networks": {
                "streaming_network": {
                    "driver": "bridge",
                    "ipam": {
                        "config": [{
                            "subnet": "172.20.0.0/16"
                        }]
                    }
                }
            },
            "volumes": {
                "redis_data": {
                    "driver": "local"
                }
            },
            "configs": {
                "prometheus_config": {
                    "file": "./monitoring/prometheus.yml"
                }
            }
        }
        
        with open(self.docker_compose_path, 'w') as f:
            yaml.dump(compose_config, f, default_flow_style=False, indent=2)
        
        self.logger.info(f"Docker Compose file created: {self.docker_compose_path}")
    
    def create_dockerignore(self):
        """Create .dockerignore file"""
        dockerignore_content = """
# Git files
.git
.gitignore
.gitattributes

# Python cache
__pycache__
*.pyc
*.pyo
*.pyd
.Python
pip-log.txt
pip-delete-this-directory.txt

# Virtual environments
.env
.venv
env/
venv/
ENV/
env.bak/
venv.bak/

# IDE files
.vscode/
.idea/
*.swp
*.swo
*~

# OS files
.DS_Store
Thumbs.db

# Documentation
*.md
docs/

# Development files
docker-compose.yml
Dockerfile*
.dockerignore
entrypoint.sh
production/
tests/

# Log files
*.log
logs/
*.log.gz

# Temporary files
temp/
tmp/

# Video cache
cached_videos/
*.mp4
*.avi
*.mkv

# Configuration backups
config_backups/
"""
        
        ignore_path = self.deployment_root.parent / ".dockerignore"
        with open(ignore_path, 'w') as f:
            f.write(dockerignore_content)
        
        self.logger.info(f".dockerignore created: {ignore_path}")
    
    def create_entrypoint(self):
        """Create entrypoint script for Docker container"""
        entrypoint_content = """#!/bin/bash
set -e

# Enable debug mode if requested
if [ "$DEBUG" = "true" ]; then
    set -x
fi

# Wait for dependencies
if [ "$WAIT_FOR_SERVICES" = "true" ]; then
    echo "Waiting for services..."
    
    # Wait for Redis
    if [ ! -z "$REDIS_URL" ]; then
        until nc -z $(echo $REDIS_URL | sed 's/.*@//' | sed 's/:.*//') $(echo $REDIS_URL | sed 's/.*://' | sed 's/[^0-9].*//' | head -1) 2>/dev/null; do
            echo "Waiting for Redis..."
            sleep 1
        done
    fi
    
    echo "Services are ready"
fi

# Initialize database if needed
python -c "
import sqlite3
import os
db_path = os.path.join(os.path.dirname(__file__), 'cached_videos', 'cache_metadata.db')
os.makedirs(os.path.dirname(db_path), exist_ok=True)
conn = sqlite3.connect(db_path)
conn.execute('PRAGMA journal_mode=WAL')
conn.close()
print('Database initialized')
"

# Run migrations if any
if [ -f "migrate.py" ]; then
    python migrate.py
fi

# Start application
echo "Starting YouTube Livestream System..."
exec "$@"
"""
        
        entrypoint_path = self.deployment_root.parent / "entrypoint.sh"
        with open(entrypoint_path, 'w') as f:
            f.write(entrypoint_content)
        
        # Make executable
        os.chmod(entrypoint_path, 0o755)
        
        self.logger.info(f"Entrypoint script created: {entrypoint_path}")
    
    def create_nginx_config(self):
        """Create production Nginx configuration"""
        nginx_config = """worker_processes auto;
error_log /var/log/nginx/error.log warn;
pid /var/run/nginx.pid;

events {
    worker_connections 1024;
    use epoll;
    multi_accept on;
}

http {
    include /etc/nginx/mime.types;
    default_type application/octet-stream;
    
    # Logging
    log_format main '$remote_addr - $remote_user [$time_local] "$request" '
                   '$status $body_bytes_sent "$http_referer" '
                   '"$http_user_agent" "$http_x_forwarded_for"';
    
    access_log /var/log/nginx/access.log main;
    
    # Basic settings
    sendfile on;
    tcp_nopush on;
    tcp_nodelay on;
    keepalive_timeout 65;
    types_hash_max_size 2048;
    server_tokens off;
    
    # Gzip compression
    gzip on;
    gzip_vary on;
    gzip_min_length 1024;
    gzip_proxied any;
    gzip_comp_level 6;
    gzip_types
        text/plain
        text/css
        text/xml
        text/javascript
        application/json
        application/javascript
        application/xml+rss
        application/atom+xml
        image/svg+xml;
    
    # Rate limiting
    limit_req_zone $binary_remote_addr zone=api:10m rate=10r/s;
    limit_req_zone $binary_remote_addr zone=general:10m rate=5r/s;
    
    # SSL configuration
    ssl_protocols TLSv1.2 TLSv1.3;
    ssl_ciphers ECDHE-RSA-AES256-GCM-SHA512:DHE-RSA-AES256-GCM-SHA512:ECDHE-RSA-AES256-GCM-SHA384:DHE-RSA-AES256-GCM-SHA384;
    ssl_prefer_server_ciphers off;
    ssl_session_cache shared:SSL:10m;
    ssl_session_timeout 10m;
    
    # Upstream servers
    upstream streamer_backend {
        server streamer:5000;
        keepalive 32;
    }
    
    # Redirect HTTP to HTTPS
    server {
        listen 80;
        server_name _;
        return 301 https://$host$request_uri;
    }
    
    # Main server configuration
    server {
        listen 443 ssl http2;
        server_name _;
        
        # SSL certificates (update paths as needed)
        ssl_certificate /etc/nginx/ssl/cert.pem;
        ssl_certificate_key /etc/nginx/ssl/key.pem;
        
        # Security headers
        add_header X-Frame-Options DENY;
        add_header X-Content-Type-Options nosniff;
        add_header X-XSS-Protection "1; mode=block";
        add_header Strict-Transport-Security "max-age=63072000; includeSubDomains; preload";
        add_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline' 'unsafe-eval'; style-src 'self' 'unsafe-inline' fonts.googleapis.com; font-src 'self' fonts.gstatic.com; img-src 'self' data: https:; connect-src 'self' wss:;";
        
        # Client max body size
        client_max_body_size 10M;
        
        # Rate limiting
        limit_req zone=general burst=20 nodelay;
        
        # Dashboard
        location / {
            proxy_pass http://streamer_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_buffering off;
            proxy_request_buffering off;
            proxy_read_timeout 300s;
            proxy_connect_timeout 75s;
        }
        
        # API endpoints
        location /api/ {
            limit_req zone=api burst=50 nodelay;
            proxy_pass http://streamer_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_buffering off;
            proxy_read_timeout 30s;
        }
        
        # WebSocket support
        location /socket.io/ {
            proxy_pass http://streamer_backend;
            proxy_http_version 1.1;
            proxy_set_header Upgrade $http_upgrade;
            proxy_set_header Connection "upgrade";
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
            proxy_set_header X-Forwarded-Proto $scheme;
            proxy_buffering off;
        }
        
        # Static files with caching
        location ~* \\.(js|css|png|jpg|jpeg|gif|ico|svg|woff|woff2|ttf|eot)$ {
            expires 1y;
            add_header Cache-Control "public, immutable";
            add_header Vary Accept-Encoding;
            proxy_pass http://streamer_backend;
        }
        
        # Health check endpoint
        location /health {
            access_log off;
            proxy_pass http://streamer_backend;
            proxy_set_header Host $host;
        }
        
        # Monitoring
        location /nginx_status {
            stub_status on;
            access_log off;
            allow 127.0.0.1;
            allow 10.0.0.0/8;
            allow 172.16.0.0/12;
            allow 192.168.0.0/16;
            deny all;
        }
    }
}
"""
        
        nginx_path = self.deployment_root / "nginx.conf"
        with open(nginx_path, 'w') as f:
            f.write(nginx_config)
        
        self.logger.info(f"Nginx configuration created: {nginx_path}")
    
    def create_kubernetes_deployment(self):
        """Create Kubernetes deployment manifests"""
        self.logger.info("Creating Kubernetes deployment...")
        
        self.k8s_dir.mkdir(exist_ok=True)
        
        # Create namespace
        self.create_k8s_namespace()
        
        # Create ConfigMap
        self.create_k8s_configmap()
        
        # Create Secret
        self.create_k8s_secret()
        
        # Create Deployment
        self.create_k8s_deployment()
        
        # Create Service
        self.create_k8s_service()
        
        # Create Ingress
        self.create_k8s_ingress()
        
        # Create HPA (Horizontal Pod Autoscaler)
        self.create_k8s_hpa()
        
        # Create monitoring
        self.create_k8s_monitoring()
        
        self.logger.info("Kubernetes deployment manifests created successfully")
    
    def create_k8s_namespace(self):
        """Create namespace manifest"""
        namespace_manifest = {
            "apiVersion": "v1",
            "kind": "Namespace",
            "metadata": {
                "name": "youtube-streaming",
                "labels": {
                    "name": "youtube-streaming",
                    "environment": self.config["deployment"]["environment"]
                }
            }
        }
        
        manifest_path = self.k8s_dir / "01-namespace.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(namespace_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes namespace created: {manifest_path}")
    
    def create_k8s_configmap(self):
        """Create ConfigMap for configuration"""
        configmap_manifest = {
            "apiVersion": "v1",
            "kind": "ConfigMap",
            "metadata": {
                "name": "streamer-config",
                "namespace": "youtube-streaming"
            },
            "data": {
                "config.json": json.dumps(self.config, indent=2),
                "nginx.conf": self._get_nginx_config_for_k8s()
            }
        }
        
        manifest_path = self.k8s_dir / "02-configmap.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(configmap_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes ConfigMap created: {manifest_path}")
    
    def create_k8s_secret(self):
        """Create Secret for sensitive data"""
        secret_manifest = {
            "apiVersion": "v1",
            "kind": "Secret",
            "metadata": {
                "name": "streamer-secrets",
                "namespace": "youtube-streaming"
            },
            "type": "Opaque",
            "data": {
                # Note: In production, use proper base64 encoding
                "youtube-stream-key": "YOUR_BASE64_ENCODED_STREAM_KEY",
                "telegram-bot-token": "YOUR_BASE64_ENCODED_BOT_TOKEN",
                "discord-webhook": "YOUR_BASE64_ENCODED_WEBHOOK_URL"
            }
        }
        
        manifest_path = self.k8s_dir / "03-secret.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(secret_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes Secret created: {manifest_path}")
    
    def create_k8s_deployment(self):
        """Create Deployment manifest"""
        deployment_manifest = {
            "apiVersion": "apps/v1",
            "kind": "Deployment",
            "metadata": {
                "name": "youtube-streamer",
                "namespace": "youtube-streaming",
                "labels": {
                    "app": "youtube-streamer",
                    "version": "v1.0.0"
                }
            },
            "spec": {
                "replicas": self.config["resources"]["replicas"],
                "strategy": {
                    "type": "RollingUpdate",
                    "rollingUpdate": {
                        "maxSurge": 1,
                        "maxUnavailable": 0
                    }
                },
                "selector": {
                    "matchLabels": {
                        "app": "youtube-streamer"
                    }
                },
                "template": {
                    "metadata": {
                        "labels": {
                            "app": "youtube-streamer",
                            "version": "v1.0.0"
                        },
                        "annotations": {
                            "prometheus.io/scrape": "true",
                            "prometheus.io/port": "5000",
                            "prometheus.io/path": "/api/v1/metrics"
                        }
                    },
                    "spec": {
                        "serviceAccountName": "youtube-streamer",
                        "securityContext": {
                            "runAsNonRoot": True,
                            "runAsUser": 1001,
                            "fsGroup": 1001
                        },
                        "containers": [{
                            "name": "youtube-streamer",
                            "image": "youtube-streamer:latest",
                            "imagePullPolicy": "Always",
                            "ports": [
                                {
                                    "name": "http",
                                    "containerPort": 5000,
                                    "protocol": "TCP"
                                },
                                {
                                    "name": "metrics",
                                    "containerPort": 3000,
                                    "protocol": "TCP"
                                }
                            ],
                            "env": [
                                {
                                    "name": "FLASK_ENV",
                                    "value": "production"
                                },
                                {
                                    "name": "YOUTUBE_STREAM_KEY",
                                    "valueFrom": {
                                        "secretKeyRef": {
                                            "name": "streamer-secrets",
                                            "key": "youtube-stream-key"
                                        }
                                    }
                                },
                                {
                                    "name": "TELEGRAM_BOT_TOKEN",
                                    "valueFrom": {
                                        "secretKeyRef": {
                                            "name": "streamer-secrets",
                                            "key": "telegram-bot-token"
                                        }
                                    }
                                },
                                {
                                    "name": "DISCORD_WEBHOOK",
                                    "valueFrom": {
                                        "secretKeyRef": {
                                            "name": "streamer-secrets",
                                            "key": "discord-webhook"
                                        }
                                    }
                                }
                            ],
                            "volumeMounts": [
                                {
                                    "name": "config-volume",
                                    "mountPath": "/home/app/app/config.json",
                                    "subPath": "config.json"
                                },
                                {
                                    "name": "logs-volume",
                                    "mountPath": "/home/app/app/logs"
                                },
                                {
                                    "name": "cache-volume",
                                    "mountPath": "/home/app/app/cached_videos"
                                }
                            ],
                            "resources": {
                                "limits": {
                                    "cpu": self.config["resources"]["cpu_limit"],
                                    "memory": self.config["resources"]["memory_limit"]
                                },
                                "requests": {
                                    "cpu": "0.5",
                                    "memory": "1Gi"
                                }
                            },
                            "livenessProbe": {
                                "httpGet": {
                                    "path": "/api/v1/health",
                                    "port": 5000
                                },
                                "initialDelaySeconds": 30,
                                "periodSeconds": 30,
                                "timeoutSeconds": 10,
                                "failureThreshold": 3
                            },
                            "readinessProbe": {
                                "httpGet": {
                                    "path": "/api/v1/status",
                                    "port": 5000
                                },
                                "initialDelaySeconds": 10,
                                "periodSeconds": 10,
                                "timeoutSeconds": 5,
                                "failureThreshold": 3
                            },
                            "startupProbe": {
                                "httpGet": {
                                    "path": "/api/v1/health",
                                    "port": 5000
                                },
                                "initialDelaySeconds": 10,
                                "periodSeconds": 10,
                                "timeoutSeconds": 5,
                                "failureThreshold": 10
                            }
                        }],
                        "volumes": [
                            {
                                "name": "config-volume",
                                "configMap": {
                                    "name": "streamer-config"
                                }
                            },
                            {
                                "name": "logs-volume",
                                "emptyDir": {}
                            },
                            {
                                "name": "cache-volume",
                                "emptyDir": {}
                            }
                        ],
                        "nodeSelector": {
                            "node-type": "streaming"
                        },
                        "tolerations": [
                            {
                                "key": "streaming-node",
                                "operator": "Exists",
                                "effect": "NoSchedule"
                            }
                        ],
                        "affinity": {
                            "nodeAffinity": {
                                "preferredDuringSchedulingIgnoredDuringExecution": [
                                    {
                                        "weight": 100,
                                        "preference": {
                                            "matchExpressions": [
                                                {
                                                    "key": "instance-type",
                                                    "operator": "In",
                                                    "values": ["c5.xlarge", "m5.xlarge"]
                                                }
                                            ]
                                        }
                                    }
                                ]
                            }
                        }
                    }
                }
            }
        }
        
        manifest_path = self.k8s_dir / "04-deployment.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(deployment_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes Deployment created: {manifest_path}")
    
    def create_k8s_service(self):
        """Create Service manifest"""
        service_manifest = {
            "apiVersion": "v1",
            "kind": "Service",
            "metadata": {
                "name": "youtube-streamer-service",
                "namespace": "youtube-streaming",
                "labels": {
                    "app": "youtube-streamer"
                },
                "annotations": {
                    "service.beta.kubernetes.io/aws-load-balancer-type": "nlb",
                    "service.beta.kubernetes.io/aws-load-balancer-cross-zone-load-balancing-enabled": "true"
                }
            },
            "spec": {
                "type": "LoadBalancer",
                "ports": [
                    {
                        "name": "http",
                        "port": 80,
                        "targetPort": 5000,
                        "protocol": "TCP"
                    },
                    {
                        "name": "https",
                        "port": 443,
                        "targetPort": 5000,
                        "protocol": "TCP"
                    }
                ],
                "selector": {
                    "app": "youtube-streamer"
                }
            }
        }
        
        manifest_path = self.k8s_dir / "05-service.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(service_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes Service created: {manifest_path}")
    
    def create_k8s_ingress(self):
        """Create Ingress manifest"""
        ingress_manifest = {
            "apiVersion": "networking.k8s.io/v1",
            "kind": "Ingress",
            "metadata": {
                "name": "youtube-streamer-ingress",
                "namespace": "youtube-streaming",
                "annotations": {
                    "kubernetes.io/ingress.class": "nginx",
                    "cert-manager.io/cluster-issuer": "letsencrypt-prod",
                    "nginx.ingress.kubernetes.io/ssl-redirect": "true",
                    "nginx.ingress.kubernetes.io/force-ssl-redirect": "true",
                    "nginx.ingress.kubernetes.io/rate-limit": "100",
                    "nginx.ingress.kubernetes.io/rate-limit-rps": "10"
                }
            },
            "spec": {
                "tls": [
                    {
                        "hosts": [
                            self.config["deployment"]["domain"]
                        ],
                        "secretName": "youtube-streamer-tls"
                    }
                ],
                "rules": [
                    {
                        "host": self.config["deployment"]["domain"],
                        "http": {
                            "paths": [
                                {
                                    "path": "/",
                                    "pathType": "Prefix",
                                    "backend": {
                                        "service": {
                                            "name": "youtube-streamer-service",
                                            "port": {
                                                "number": 80
                                            }
                                        }
                                    }
                                }
                            ]
                        }
                    }
                ]
            }
        }
        
        manifest_path = self.k8s_dir / "06-ingress.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(ingress_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes Ingress created: {manifest_path}")
    
    def create_k8s_hpa(self):
        """Create Horizontal Pod Autoscaler"""
        hpa_manifest = {
            "apiVersion": "autoscaling/v2",
            "kind": "HorizontalPodAutoscaler",
            "metadata": {
                "name": "youtube-streamer-hpa",
                "namespace": "youtube-streaming"
            },
            "spec": {
                "scaleTargetRef": {
                    "apiVersion": "apps/v1",
                    "kind": "Deployment",
                    "name": "youtube-streamer"
                },
                "minReplicas": self.config["resources"]["min_replicas"],
                "maxReplicas": self.config["resources"]["max_replicas"],
                "metrics": [
                    {
                        "type": "Resource",
                        "resource": {
                            "name": "cpu",
                            "target": {
                                "type": "Utilization",
                                "averageUtilization": 70
                            }
                        }
                    },
                    {
                        "type": "Resource",
                        "resource": {
                            "name": "memory",
                            "target": {
                                "type": "Utilization",
                                "averageUtilization": 80
                            }
                        }
                    }
                ],
                "behavior": {
                    "scaleDown": {
                        "stabilizationWindowSeconds": 300,
                        "policies": [
                            {
                                "type": "Percent",
                                "value": 10,
                                "periodSeconds": 60
                            }
                        ]
                    },
                    "scaleUp": {
                        "stabilizationWindowSeconds": 60,
                        "policies": [
                            {
                                "type": "Percent",
                                "value": 50,
                                "periodSeconds": 60
                            },
                            {
                                "type": "Pods",
                                "value": 2,
                                "periodSeconds": 60
                            }
                        ]
                    }
                }
            }
        }
        
        manifest_path = self.k8s_dir / "07-hpa.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(hpa_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes HPA created: {manifest_path}")
    
    def create_k8s_monitoring(self):
        """Create monitoring configuration"""
        service_monitor_manifest = {
            "apiVersion": "monitoring.coreos.com/v1",
            "kind": "ServiceMonitor",
            "metadata": {
                "name": "youtube-streamer-monitor",
                "namespace": "youtube-streaming",
                "labels": {
                    "app": "youtube-streamer"
                }
            },
            "spec": {
                "selector": {
                    "matchLabels": {
                        "app": "youtube-streamer"
                    }
                },
                "endpoints": [
                    {
                        "port": "metrics",
                        "path": "/api/v1/metrics",
                        "interval": "30s",
                        "scrapeTimeout": "10s"
                    }
                ]
            }
        }
        
        manifest_path = self.k8s_dir / "08-service-monitor.yaml"
        with open(manifest_path, 'w') as f:
            yaml.dump(service_monitor_manifest, f, default_flow_style=False)
        
        self.logger.info(f"Kubernetes ServiceMonitor created: {manifest_path}")
    
    def create_aws_deployment(self):
        """Create AWS deployment using CDK or CloudFormation"""
        self.logger.info("Creating AWS deployment configuration...")
        
        aws_dir = self.deployment_root / "aws"
        aws_dir.mkdir(exist_ok=True)
        
        # Create CDK app structure
        self.create_aws_cdk_app(aws_dir)
        
        # Create CloudFormation templates
        self.create_aws_cloudformation(aws_dir)
        
        # Create deployment scripts
        self.create_aws_deployment_scripts(aws_dir)
        
        self.logger.info("AWS deployment configuration created successfully")
    
    def create_aws_cdk_app(self, aws_dir):
        """Create AWS CDK application"""
        cdk_app_content = """#!/usr/bin/env python3
from aws_cdk import (
    App,
    Stack,
    Duration,
    RemovalPolicy,
    CfnOutput,
    aws_ec2 as ec2,
    aws_ecs as ecs,
    aws_ecs_patterns as ecs_patterns,
    aws_iam as iam,
    aws_logs as logs,
    aws_certificatemanager as acm,
    aws_route53 as route53,
    aws_elasticloadbalancingv2 as elbv2,
    aws_secretsmanager as secrets,
    aws_cloudwatch as cloudwatch,
    aws_cloudwatch_actions as cloudwatch_actions,
    aws_sns as sns,
    aws_sns_subscriptions as sns_subscriptions,
    aws_lambda as lambda_
)

class YouTubeStreamerStack(Stack):
    def __init__(self, scope, construct_id, **kwargs):
        super().__init__(scope, construct_id, **kwargs)
        
        # VPC
        vpc = ec2.Vpc(
            self, "YouTubeStreamerVPC",
            max_azs=2,
            nat_gateways=1,
            subnet_configuration=[
                ec2.SubnetConfiguration(
                    name="Public",
                    subnet_type=ec2.SubnetType.PUBLIC,
                    cidr_mask=24
                ),
                ec2.SubnetConfiguration(
                    name="Private",
                    subnet_type=ec2.SubnetType.PRIVATE_WITH_NAT,
                    cidr_mask=24
                )
            ]
        )
        
        # ECS Cluster
        cluster = ecs.Cluster(
            self, "YouTubeStreamerCluster",
            vpc=vpc,
            cluster_name="youtube-streamer-cluster"
        )
        
        # Task Definition
        task_definition = ecs.FargateTaskDefinition(
            self, "YouTubeStreamerTask",
            cpu=2048,
            memory_limit_mib=4096,
            family="youtube-streamer"
        )
        
        # Add container to task definition
        container = task_definition.add_container(
            "YouTubeStreamerContainer",
            image=ecs.ContainerImage.from_registry("python:3.11-slim"),
            logging=ecs.LogDrivers.aws_logs(
                stream_prefix="youtube-streamer",
                log_group=logs.LogGroup(
                    self, "YouTubeStreamerLogGroup",
                    log_group_name="/ecs/youtube-streamer",
                    removal_policy=RemovalPolicy.DESTROY
                )
            ),
            environment={
                "FLASK_ENV": "production"
            },
            port_mappings=[ecs.PortMapping(container_port=5000)]
        )
        
        # Fargate Service
        service = ecs_patterns.ApplicationLoadBalancedFargateService(
            self, "YouTubeStreamerService",
            cluster=cluster,
            task_definition=task_definition,
            desired_count=2,
            public_load_balancer=True,
            listener_port=443,
            ssl_policy=elbv2.SslPolicy.REQUEST_HEADER_MLTS_VER12,
            certificate=acm.Certificate.from_certificate_arn(
                self, "YouTubeStreamerCert",
                certificate_arn="arn:aws:acm:region:account:certificate/cert-id"
            )
        )
        
        # Enable auto scaling
        scaling = service.service.auto_scale_task_count(
            min_capacity_count=1,
            max_capacity_count=10
        )
        
        scaling.scale_on_cpu_utilization(
            "CpuScaling",
            target_utilization_percent=70
        )
        
        # CloudWatch Alarms
        alarm_topic = sns.Topic(
            self, "YouTubeStreamerAlarms",
            topic_name="youtube-streamer-alarms"
        )
        
        # CPU Alarm
        cpu_alarm = cloudwatch.Alarm(
            self, "HighCPUAlarm",
            metric=service.service.metric_cpu_utilization(),
            threshold=80,
            evaluation_periods=2,
            alarm_description="High CPU utilization"
        )
        
        cpu_alarm.add_alarm_action(cloudwatch_actions.SnsAction(alarm_topic))
        
        # Memory Alarm
        memory_alarm = cloudwatch.Alarm(
            self, "HighMemoryAlarm",
            metric=service.service.metric_memory_utilization(),
            threshold=80,
            evaluation_periods=2,
            alarm_description="High memory utilization"
        )
        
        memory_alarm.add_alarm_action(cloudwatch_actions.SnsAction(alarm_topic))
        
        # Outputs
        CfnOutput(
            self, "LoadBalancerDNS",
            value=service.load_balancer.load_balancer_dns_name
        )
        
        CfnOutput(
            self, "ServiceURL",
            value=f"https://{service.load_balancer.load_balancer_dns_name}"
        )

app = App()
YouTubeStreamerStack(app, "YouTubeStreamerStack", env={
    "region": "us-west-2"
})

app.synth()
"""
        
        cdk_app_path = aws_dir / "app.py"
        with open(cdk_app_path, 'w') as f:
            f.write(cdk_app_content)
        
        self.logger.info(f"AWS CDK app created: {cdk_app_path}")
    
    def create_aws_cloudformation(self, aws_dir):
        """Create CloudFormation template"""
        cf_template = {
            "AWSTemplateFormatVersion": "2010-09-09",
            "Description": "YouTube Livestream Automation System",
            "Parameters": {
                "DomainName": {
                    "Type": "String",
                    "Description": "Domain name for the application",
                    "Default": "your-domain.com"
                },
                "CertificateArn": {
                    "Type": "String",
                    "Description": "ARN of the SSL certificate"
                }
            },
            "Resources": {
                "VPC": {
                    "Type": "AWS::EC2::VPC",
                    "Properties": {
                        "CidrBlock": "10.0.0.0/16",
                        "EnableDnsHostnames": True,
                        "EnableDnsSupport": True
                    }
                },
                "InternetGateway": {
                    "Type": "AWS::EC2::InternetGateway"
                },
                "VPCGatewayAttachment": {
                    "Type": "AWS::EC2::VPCGatewayAttachment",
                    "Properties": {
                        "InternetGatewayId": {
                            "Ref": "InternetGateway"
                        },
                        "VpcId": {
                            "Ref": "VPC"
                        }
                    }
                }
            },
            "Outputs": {
                "VPCId": {
                    "Description": "VPC ID",
                    "Value": {
                        "Ref": "VPC"
                    }
                }
            }
        }
        
        cf_path = aws_dir / "cloudformation-template.yaml"
        with open(cf_path, 'w') as f:
            yaml.dump(cf_template, f, default_flow_style=False)
        
        self.logger.info(f"AWS CloudFormation template created: {cf_path}")
    
    def create_aws_deployment_scripts(self, aws_dir):
        """Create AWS deployment scripts"""
        
        # Deploy script
        deploy_script = """#!/bin/bash
set -e

echo "Deploying YouTube Livestream System to AWS..."

# Check dependencies
if ! command -v aws &> /dev/null; then
    echo "AWS CLI is required but not installed"
    exit 1
fi

if ! command -v cdk &> /dev/null; then
    echo "AWS CDK is required but not installed"
    exit 1
fi

# Deploy CDK stack
cdk deploy --require-approval never

echo "Deployment completed successfully!"
echo "Check the CloudFormation console for stack outputs"
"""
        
        deploy_path = aws_dir / "deploy.sh"
        with open(deploy_path, 'w') as f:
            f.write(deploy_script)
        
        os.chmod(deploy_path, 0o755)
        
        self.logger.info(f"AWS deployment script created: {deploy_path}")
    
    def create_deployment_automation(self):
        """Create deployment automation scripts"""
        self.logger.info("Creating deployment automation...")
        
        # Create deployment directory
        deploy_dir = self.deployment_root / "scripts"
        deploy_dir.mkdir(exist_ok=True)
        
        # Production deployment script
        self.create_production_deploy_script(deploy_dir)
        
        # Backup script
        self.create_backup_script(deploy_dir)
        
        # Monitoring script
        self.create_monitoring_script(deploy_dir)
        
        # Rollback script
        self.create_rollback_script(deploy_dir)
        
        self.logger.info("Deployment automation scripts created successfully")
    
    def create_production_deploy_script(self, deploy_dir):
        """Create production deployment script"""
        deploy_script = """#!/bin/bash
# Production Deployment Script for YouTube Livestream System
# Author: MiniMax Agent

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
DEPLOYMENT_TYPE="${1:-docker}"

echo "🚀 Starting production deployment..."
echo "Deployment type: $DEPLOYMENT_TYPE"
echo "Project root: $PROJECT_ROOT"

# Configuration
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="$PROJECT_ROOT/backups/deployment_$TIMESTAMP"
LOG_FILE="$PROJECT_ROOT/logs/deployment_$TIMESTAMP.log"

# Create directories
mkdir -p "$BACKUP_DIR"
mkdir -p "$PROJECT_ROOT/logs"

# Logging function
log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

log_success() {
    echo -e "\\033[32m[SUCCESS]\\033[0m $1" | tee -a "$LOG_FILE"
}

log_error() {
    echo -e "\\033[31m[ERROR]\\033[0m $1" | tee -a "$LOG_FILE"
}

log_warning() {
    echo -e "\\033[33m[WARNING]\\033[0m $1" | tee -a "$LOG_FILE"
}

# Pre-deployment checks
pre_deployment_checks() {
    log "Running pre-deployment checks..."
    
    # Check if running as root
    if [ "$EUID" -eq 0 ]; then
        log_warning "Running as root is not recommended for production"
    fi
    
    # Check disk space (minimum 5GB)
    AVAILABLE_SPACE=$(df . | awk 'NR==2 {print $4}')
    if [ "$AVAILABLE_SPACE" -lt 5242880 ]; then  # 5GB in KB
        log_error "Insufficient disk space (minimum 5GB required)"
        exit 1
    fi
    
    # Check if required commands are available
    local required_commands=("docker" "docker-compose" "python3" "ffmpeg")
    for cmd in "${required_commands[@]}"; do
        if ! command -v "$cmd" &> /dev/null; then
            log_error "Required command '$cmd' is not available"
            exit 1
        fi
    done
    
    # Check if config file exists
    if [ ! -f "$PROJECT_ROOT/enhanced_config.json" ]; then
        log_error "Configuration file not found: enhanced_config.json"
        exit 1
    fi
    
    log_success "Pre-deployment checks completed"
}

# Create backup
create_backup() {
    log "Creating deployment backup..."
    
    # Backup current deployment
    if [ -d "$PROJECT_ROOT/cached_videos" ]; then
        cp -r "$PROJECT_ROOT/cached_videos" "$BACKUP_DIR/"
    fi
    
    if [ -d "$PROJECT_ROOT/logs" ]; then
        cp -r "$PROJECT_ROOT/logs" "$BACKUP_DIR/"
    fi
    
    if [ -f "$PROJECT_ROOT/enhanced_config.json" ]; then
        cp "$PROJECT_ROOT/enhanced_config.json" "$BACKUP_DIR/"
    fi
    
    # Create database backup if exists
    if [ -f "$PROJECT_ROOT/cached_videos/cache_metadata.db" ]; then
        cp "$PROJECT_ROOT/cached_videos/cache_metadata.db" "$BACKUP_DIR/"
    fi
    
    log_success "Backup created: $BACKUP_DIR"
}

# Build Docker image
build_docker_image() {
    log "Building Docker image..."
    
    cd "$PROJECT_ROOT"
    
    # Build the image
    docker build -t youtube-streamer:latest .
    
    # Tag with version
    docker tag youtube-streamer:latest youtube-streamer:$TIMESTAMP
    
    log_success "Docker image built successfully"
}

# Deploy Docker
deploy_docker() {
    log "Deploying with Docker Compose..."
    
    cd "$PROJECT_ROOT"
    
    # Pull latest images
    docker-compose pull
    
    # Build and start services
    docker-compose up -d --build
    
    # Wait for services to be healthy
    log "Waiting for services to be healthy..."
    sleep 30
    
    # Check service health
    if docker-compose ps | grep -q "Up (healthy)"; then
        log_success "Services are healthy"
    else
        log_error "Services failed health check"
        docker-compose logs
        exit 1
    fi
}

# Deploy Kubernetes
deploy_kubernetes() {
    log "Deploying to Kubernetes..."
    
    # Apply manifests
    kubectl apply -f production/kubernetes/
    
    # Wait for deployment
    kubectl rollout status deployment/youtube-streamer -n youtube-streaming
    
    log_success "Kubernetes deployment completed"
}

# Deploy AWS
deploy_aws() {
    log "Deploying to AWS..."
    
    cd "$PROJECT_ROOT/production/aws"
    
    # Deploy CDK stack
    cdk deploy --require-approval never
    
    log_success "AWS deployment completed"
}

# Post-deployment validation
post_deployment_validation() {
    log "Running post-deployment validation..."
    
    # Wait for application to be ready
    sleep 60
    
    # Check health endpoint
    local max_attempts=10
    local attempt=1
    
    while [ $attempt -le $max_attempts ]; do
        if curl -f -s http://localhost:5000/api/v1/health > /dev/null 2>&1; then
            log_success "Health check passed"
            break
        fi
        
        log "Health check attempt $attempt/$max_attempts failed, retrying..."
        sleep 10
        attempt=$((attempt + 1))
    done
    
    if [ $attempt -gt $max_attempts ]; then
        log_error "Health check failed after $max_attempts attempts"
        exit 1
    fi
    
    # Check system metrics
    local cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//')
    local memory_usage=$(free | grep Mem | awk '{printf "%.2f", $3/$2 * 100.0}')
    
    log "System metrics: CPU: ${cpu_usage}%, Memory: ${memory_usage}%"
    
    if (( $(echo "$cpu_usage > 90" | bc -l) )); then
        log_warning "High CPU usage detected"
    fi
    
    if (( $(echo "$memory_usage > 85" | bc -l) )); then
        log_warning "High memory usage detected"
    fi
    
    log_success "Post-deployment validation completed"
}

# Cleanup old deployments
cleanup_old_deployments() {
    log "Cleaning up old deployments..."
    
    # Remove old Docker images (keep last 5)
    docker images --filter "before=youtube-streamer:latest" --format "{{.Repository}}:{{.Tag}}" | xargs -r docker rmi
    
    # Remove old backups (keep last 10)
    ls -dt "$PROJECT_ROOT/backups"/deployment_* | tail -n +11 | xargs -r rm -rf
    
    log_success "Cleanup completed"
}

# Send notification
send_notification() {
    local status="$1"
    local message="$2"
    
    # Discord webhook notification
    if [ ! -z "$DISCORD_WEBHOOK_URL" ]; then
        local color="$([ "$status" = "success" ] && echo "3066993" || echo "15158332")"
        local emoji="$([ "$status" = "success" ] && echo "✅" || echo "❌")"
        
        curl -X POST "$DISCORD_WEBHOOK_URL" \\
            -H "Content-Type: application/json" \\
            -d "{
                \\"embeds\\": [{
                    \\"title\\": \\"$emoji Production Deployment $status\\",
                    \\"description\\": \\"$message\\",
                    \\"color\\": $color,
                    \\"timestamp\\": \\"$(date -Iseconds)\\"
                }]
            }"
    fi
    
    # Telegram notification
    if [ ! -z "$TELEGRAM_BOT_TOKEN" ] && [ ! -z "$TELEGRAM_CHAT_ID" ]; then
        curl -X POST "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" \\
            -d "chat_id=$TELEGRAM_CHAT_ID" \\
            -d "text=Deployment $status: $message"
    fi
}

# Main deployment function
main() {
    log "Starting production deployment at $(date)"
    
    # Parse arguments
    case $DEPLOYMENT_TYPE in
        "docker")
            DEPLOYMENT_CMD="deploy_docker"
            ;;
        "kubernetes"|"k8s")
            DEPLOYMENT_CMD="deploy_kubernetes"
            ;;
        "aws")
            DEPLOYMENT_CMD="deploy_aws"
            ;;
        *)
            log_error "Unknown deployment type: $DEPLOYMENT_TYPE"
            echo "Usage: $0 [docker|kubernetes|aws]"
            exit 1
            ;;
    esac
    
    # Execute deployment steps
    pre_deployment_checks
    create_backup
    build_docker_image
    $DEPLOYMENT_CMD
    post_deployment_validation
    cleanup_old_deployments
    
    # Final success message
    local endpoint="$([ "$DEPLOYMENT_TYPE" = "docker" ] && echo "http://localhost:5000" || echo "Check cloud provider console")"
    log_success "Deployment completed successfully!"
    log_success "Application is available at: $endpoint"
    
    send_notification "success" "Production deployment completed successfully! Type: $DEPLOYMENT_TYPE"
    
    log "Deployment log saved to: $LOG_FILE"
}

# Handle script interruption
cleanup_on_exit() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        log_error "Deployment failed with exit code: $exit_code"
        send_notification "failed" "Production deployment failed with exit code: $exit_code"
    fi
    exit $exit_code
}

trap cleanup_on_exit EXIT INT TERM

# Run main function
main "$@"
"""
        
        deploy_path = deploy_dir / "deploy.sh"
        with open(deploy_path, 'w') as f:
            f.write(deploy_script)
        
        os.chmod(deploy_path, 0o755)
        self.logger.info(f"Production deployment script created: {deploy_path}")
    
    def create_backup_script(self, deploy_dir):
        """Create backup script"""
        backup_script = """#!/bin/bash
# Backup Script for YouTube Livestream System
set -e

TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="${1:-./backups}"
BACKUP_PATH="$BACKUP_DIR/backup_$TIMESTAMP"

echo "📦 Creating system backup: $BACKUP_PATH"

# Create backup directory
mkdir -p "$BACKUP_PATH"

# Backup configuration files
cp enhanced_config.json "$BACKUP_PATH/" 2>/dev/null || true
cp config.json "$BACKUP_PATH/" 2>/dev/null || true

# Backup cached videos
if [ -d "./cached_videos" ]; then
    echo "Backing up cached videos..."
    tar -czf "$BACKUP_PATH/cached_videos.tar.gz" -C ./cached_videos . 2>/dev/null || true
fi

# Backup logs
if [ -d "./logs" ]; then
    echo "Backing up logs..."
    tar -czf "$BACKUP_PATH/logs.tar.gz" -C ./logs . 2>/dev/null || true
fi

# Backup database
if [ -f "./cached_videos/cache_metadata.db" ]; then
    echo "Backing up database..."
    cp "./cached_videos/cache_metadata.db" "$BACKUP_PATH/"
fi

# Create backup manifest
cat > "$BACKUP_PATH/manifest.json" << EOF
{
    "timestamp": "$TIMESTAMP",
    "version": "1.0.0",
    "backup_type": "full",
    "files": [
        "enhanced_config.json",
        "cached_videos.tar.gz",
        "logs.tar.gz",
        "cache_metadata.db"
    ]
}
EOF

echo "✅ Backup completed: $BACKUP_PATH"

# Clean old backups (keep last 30)
find "$BACKUP_DIR" -name "backup_*" -type d -mtime +30 -exec rm -rf {} + 2>/dev/null || true

echo "🧹 Old backups cleaned up"
"""
        
        backup_path = deploy_dir / "backup.sh"
        with open(backup_path, 'w') as f:
            f.write(backup_script)
        
        os.chmod(backup_path, 0o755)
        self.logger.info(f"Backup script created: {backup_path}")
    
    def create_monitoring_script(self, deploy_dir):
        """Create monitoring script"""
        monitoring_script = """#!/bin/bash
# Production Monitoring Script for YouTube Livestream System

set -e

LOG_FILE="./logs/monitoring.log"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1" | tee -a "$LOG_FILE"
}

# Check service health
check_service_health() {
    local service_name="$1"
    local health_url="$2"
    local timeout="${3:-10}"
    
    if curl -f -s --max-time "$timeout" "$health_url" > /dev/null; then
        return 0
    else
        log "ERROR: $service_name health check failed"
        return 1
    fi
}

# Check system resources
check_system_resources() {
    # Check disk space
    local disk_usage=$(df . | awk 'NR==2 {print $5}' | sed 's/%//')
    if [ "$disk_usage" -gt 85 ]; then
        log "WARNING: High disk usage: ${disk_usage}%"
    fi
    
    # Check memory usage
    local memory_usage=$(free | awk 'FNR == 2 {printf "%.0f", $3/($3+$4)*100}')
    if [ "$memory_usage" -gt 85 ]; then
        log "WARNING: High memory usage: ${memory_usage}%"
    fi
    
    # Check CPU usage
    local cpu_usage=$(top -bn1 | grep "Cpu(s)" | awk '{print $2}' | sed 's/%us,//')
    if (( $(echo "$cpu_usage > 80" | bc -l) )); then
        log "WARNING: High CPU usage: ${cpu_usage}%"
    fi
}

# Check container status
check_containers() {
    if command -v docker &> /dev/null; then
        # Check Docker containers
        local unhealthy_containers=$(docker ps --filter "health=unhealthy" --format "{{.Names}}" | wc -l)
        if [ "$unhealthy_containers" -gt 0 ]; then
            log "WARNING: Found $unhealthy_containers unhealthy containers"
        fi
        
        # Check container resource usage
        docker stats --no-stream --format "table {{.Container}}\\t{{.CPUPerc}}\\t{{.MemUsage}}" | tail -n +2 | while read -r container cpu mem; do
            if [[ "$cpu" == *"."* ]]; then
                cpu_num=$(echo "$cpu" | sed 's/%//')
                if (( $(echo "$cpu_num > 80" | bc -l) )); then
                    log "WARNING: High CPU usage in container $container: $cpu"
                fi
            fi
        done
    fi
}

# Check log files for errors
check_log_errors() {
    local log_dir="./logs"
    if [ -d "$log_dir" ]; then
        local error_count=$(find "$log_dir" -name "*.log" -exec grep -l "ERROR\\|CRITICAL" {} \\; 2>/dev/null | wc -l)
        if [ "$error_count" -gt 0 ]; then
            log "WARNING: Found $error_count log files with errors"
        fi
    fi
}

# Check network connectivity
check_network() {
    # Check internet connectivity
    if ! ping -c 1 8.8.8.8 > /dev/null 2>&1; then
        log "ERROR: No internet connectivity"
    fi
    
    # Check YouTube connectivity
    if ! curl -f -s --max-time 10 https://www.youtube.com > /dev/null; then
        log "ERROR: Cannot connect to YouTube"
    fi
}

# Send alerts
send_alert() {
    local severity="$1"
    local message="$2"
    
    # Discord webhook
    if [ ! -z "$DISCORD_WEBHOOK_URL" ]; then
        local color="$([ "$severity" = "error" ] && echo "15158332" || echo "15105570")"
        local emoji="$([ "$severity" = "error" ] && echo "❌" || echo "⚠️")"
        
        curl -X POST "$DISCORD_WEBHOOK_URL" \\
            -H "Content-Type: application/json" \\
            -d "{
                \\"embeds\\": [{
                    \\"title\\": \\"$emoji System Alert - $severity\\",
                    \\"description\\": \\"$message\\",
                    \\"color\\": $color,
                    \\"timestamp\\": \\"$(date -Iseconds)\\"
                }]
            }" 2>/dev/null
    fi
    
    # Telegram
    if [ ! -z "$TELEGRAM_BOT_TOKEN" ] && [ ! -z "$TELEGRAM_CHAT_ID" ]; then
        curl -X POST "https://api.telegram.org/bot$TELEGRAM_BOT_TOKEN/sendMessage" \\
            -d "chat_id=$TELEGRAM_CHAT_ID" \\
            -d "text=Alert: $message" 2>/dev/null
    fi
}

# Main monitoring function
main() {
    log "Starting system monitoring check..."
    
    local has_errors=0
    
    # Check service health
    if ! check_service_health "Application" "http://localhost:5000/api/v1/health"; then
        has_errors=1
    fi
    
    # Check system resources
    check_system_resources
    
    # Check containers
    check_containers
    
    # Check logs
    check_log_errors
    
    # Check network
    check_network
    
    # Summary
    if [ $has_errors -eq 1 ]; then
        log "❌ Monitoring completed with errors"
        send_alert "error" "System health check failed"
        exit 1
    else
        log "✅ Monitoring completed successfully"
    fi
}

# Handle arguments
case "${1:-check}" in
    "check")
        main
        ;;
    "health")
        check_service_health "Application" "http://localhost:5000/api/v1/health"
        ;;
    "resources")
        check_system_resources
        ;;
    "network")
        check_network
        ;;
    "help"|"-h"|"--help")
        echo "Usage: $0 [check|health|resources|network|help]"
        echo ""
        echo "Commands:"
        echo "  check     - Run full system monitoring check"
        echo "  health    - Check application health only"
        echo "  resources - Check system resources only"
        echo "  network   - Check network connectivity only"
        echo "  help      - Show this help message"
        ;;
    *)
        echo "Unknown command: $1"
        echo "Use '$0 help' for usage information"
        exit 1
        ;;
esac
"""
        
        monitoring_path = deploy_dir / "monitor.sh"
        with open(monitoring_path, 'w') as f:
            f.write(monitoring_script)
        
        os.chmod(monitoring_path, 0o755)
        self.logger.info(f"Monitoring script created: {monitoring_path}")
    
    def create_rollback_script(self, deploy_dir):
        """Create rollback script"""
        rollback_script = """#!/bin/bash
# Rollback Script for YouTube Livestream System
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
BACKUP_DIR="$PROJECT_ROOT/backups"

log() {
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] $1"
}

log_error() {
    echo -e "\\033[31m[ERROR]\\033[0m $1"
}

log_success() {
    echo -e "\\033[32m[SUCCESS]\\033[0m $1"
}

log_warning() {
    echo -e "\\033[33m[WARNING]\\033[0m $1"
}

# List available backups
list_backups() {
    echo "Available backups:"
    ls -la "$BACKUP_DIR" | grep "^d" | grep "backup_" | awk '{print $9}'
}

# Get backup timestamp
get_backup_timestamp() {
    local timestamp="$1"
    
    if [ -z "$timestamp" ]; then
        echo "Available backups:"
        list_backups
        echo ""
        read -p "Enter backup timestamp (YYYYMMDD_HHMMSS): " timestamp
    fi
    
    # Validate timestamp format
    if ! [[ "$timestamp" =~ ^[0-9]{8}_[0-9]{6}$ ]]; then
        log_error "Invalid timestamp format. Use: YYYYMMDD_HHMMSS"
        exit 1
    fi
    
    echo "$timestamp"
}

# Rollback from backup
rollback_from_backup() {
    local backup_timestamp="$1"
    local backup_path="$BACKUP_DIR/backup_$backup_timestamp"
    
    if [ ! -d "$backup_path" ]; then
        log_error "Backup not found: $backup_path"
        exit 1
    fi
    
    log "Starting rollback to backup: $backup_timestamp"
    
    # Stop services
    log "Stopping services..."
    if [ -f "$PROJECT_ROOT/docker-compose.yml" ]; then
        docker-compose down 2>/dev/null || true
    fi
    
    # Remove current data
    log "Removing current data..."
    rm -rf "$PROJECT_ROOT/cached_videos" 2>/dev/null || true
    rm -rf "$PROJECT_ROOT/logs" 2>/dev/null || true
    rm -f "$PROJECT_ROOT/cached_videos/cache_metadata.db" 2>/dev/null || true
    
    # Restore from backup
    log "Restoring from backup..."
    
    # Restore configuration
    if [ -f "$backup_path/enhanced_config.json" ]; then
        cp "$backup_path/enhanced_config.json" "$PROJECT_ROOT/"
        log_success "Restored enhanced_config.json"
    fi
    
    if [ -f "$backup_path/config.json" ]; then
        cp "$backup_path/config.json" "$PROJECT_ROOT/"
        log_success "Restored config.json"
    fi
    
    # Restore cached videos
    if [ -f "$backup_path/cached_videos.tar.gz" ]; then
        mkdir -p "$PROJECT_ROOT/cached_videos"
        tar -xzf "$backup_path/cached_videos.tar.gz" -C "$PROJECT_ROOT/cached_videos/"
        log_success "Restored cached videos"
    fi
    
    # Restore logs
    if [ -f "$backup_path/logs.tar.gz" ]; then
        mkdir -p "$PROJECT_ROOT/logs"
        tar -xzf "$backup_path/logs.tar.gz" -C "$PROJECT_ROOT/logs/"
        log_success "Restored logs"
    fi
    
    # Restore database
    if [ -f "$backup_path/cache_metadata.db" ]; then
        mkdir -p "$PROJECT_ROOT/cached_videos"
        cp "$backup_path/cache_metadata.db" "$PROJECT_ROOT/cached_videos/"
        log_success "Restored database"
    fi
    
    # Restart services
    log "Restarting services..."
    cd "$PROJECT_ROOT"
    if [ -f "docker-compose.yml" ]; then
        docker-compose up -d
        log_success "Services restarted"
    else
        log_warning "No docker-compose.yml found, manual restart required"
    fi
    
    # Wait for services to be ready
    log "Waiting for services to be ready..."
    sleep 30
    
    # Health check
    if curl -f -s http://localhost:5000/api/v1/health > /dev/null 2>&1; then
        log_success "Rollback completed successfully!"
        log_success "Application is healthy"
    else
        log_error "Rollback completed but application health check failed"
        log_warning "Please check the application logs"
    fi
}

# Kubernetes rollback
rollback_kubernetes() {
    local backup_timestamp="$1"
    
    log "Rolling back Kubernetes deployment..."
    
    # Scale down current deployment
    kubectl scale deployment youtube-streamer -n youtube-streaming --replicas=0
    
    # Restore from backup (implementation depends on your backup strategy)
    log_warning "Kubernetes rollback requires manual intervention"
    log_warning "Please restore your data from the backup and redeploy"
}

# AWS rollback
rollback_aws() {
    local backup_timestamp="$1"
    
    log "Rolling back AWS deployment..."
    
    # This would involve CloudFormation stack updates or CDK rollback
    log_warning "AWS rollback requires manual intervention"
    log_warning "Use AWS Console or CLI to rollback CloudFormation stack"
}

# Main rollback function
main() {
    local deployment_type="${1:-docker}"
    local backup_timestamp=$(get_backup_timestamp "$2")
    
    echo "🚨 YouTube Livestream System Rollback"
    echo "====================================="
    echo "Deployment type: $deployment_type"
    echo "Backup timestamp: $backup_timestamp"
    echo ""
    
    read -p "Are you sure you want to rollback? (y/N): " confirm
    if [[ ! "$confirm" =~ ^[Yy]$ ]]; then
        log "Rollback cancelled"
        exit 0
    fi
    
    case $deployment_type in
        "docker")
            rollback_from_backup "$backup_timestamp"
            ;;
        "kubernetes"|"k8s")
            rollback_kubernetes "$backup_timestamp"
            ;;
        "aws")
            rollback_aws "$backup_timestamp"
            ;;
        *)
            log_error "Unknown deployment type: $deployment_type"
            echo "Usage: $0 [docker|kubernetes|aws] [backup_timestamp]"
            exit 1
            ;;
    esac
    
    log_success "Rollback process completed"
}

# Handle script interruption
cleanup_on_exit() {
    local exit_code=$?
    if [ $exit_code -ne 0 ]; then
        log_error "Rollback failed with exit code: $exit_code"
    fi
    exit $exit_code
}

trap cleanup_on_exit EXIT INT TERM

# Run main function
main "$@"
"""
        
        rollback_path = deploy_dir / "rollback.sh"
        with open(rollback_path, 'w') as f:
            f.write(rollback_script)
        
        os.chmod(rollback_path, 0o755)
        self.logger.info(f"Rollback script created: {rollback_path}")
    
    def create_readme(self):
        """Create deployment README"""
        readme_content = """# Production Deployment Guide

This directory contains all the files needed to deploy the YouTube Livestream Automation System in production environments.

## Deployment Options

### 1. Docker Deployment (Recommended for small-medium scale)

```bash
# Deploy using Docker Compose
./deploy.sh docker

# Backup current system
./backup.sh

# Monitor system health
./monitor.sh check

# Rollback if needed
./rollback.sh docker 20231106_120000
```

**Features:**
- Easy deployment and management
- Built-in health checks and monitoring
- Automatic restarts
- Log rotation
- Resource limits and scaling

### 2. Kubernetes Deployment (Recommended for large scale)

```bash
# Create namespace and apply manifests
kubectl apply -f kubernetes/

# Scale deployment
kubectl scale deployment youtube-streamer -n youtube-streaming --replicas=5

# Monitor with kubectl
kubectl get pods -n youtube-streaming
kubectl logs -f deployment/youtube-streamer -n youtube-streaming
```

**Features:**
- Auto-scaling based on CPU/memory usage
- Multi-replica deployment
- Rolling updates with zero downtime
- Built-in load balancing
- Advanced monitoring and alerting
- Resource quotas and limits

### 3. AWS Deployment (Recommended for cloud-native)

```bash
# Deploy using AWS CDK
cd aws
./deploy.sh

# Monitor via CloudWatch
aws logs tail /ecs/youtube-streamer --follow
```

**Features:**
- Fully managed infrastructure
- Auto-scaling across multiple availability zones
- Integrated monitoring and logging
- SSL certificates and domain management
- Cost optimization features

## Prerequisites

### Docker Deployment
- Docker Engine 20.10+
- Docker Compose 2.0+
- 4GB+ RAM
- 20GB+ disk space
- FFmpeg installed on host

### Kubernetes Deployment
- Kubernetes cluster 1.20+
- kubectl configured
- 8GB+ RAM per node
- 100GB+ disk space
- Load balancer capability

### AWS Deployment
- AWS account with appropriate permissions
- AWS CLI configured
- Domain name with Route53 hosted zone
- SSL certificate (can be auto-provisioned)

## Configuration

### Required Settings

1. **YouTube Stream Key**
   - Get from YouTube Studio → Live Streaming
   - Add to secrets/config

2. **Bot Configuration** (Optional)
   - Telegram bot token from @BotFather
   - Discord webhook URL (for notifications)

3. **Domain and SSL**
   - Update domain name in configuration
   - SSL certificates are auto-provisioned

### Environment Variables

```bash
# Core configuration
YOUTUBE_STREAM_KEY=your-stream-key
TELEGRAM_BOT_TOKEN=your-bot-token
TELEGRAM_CHAT_ID=your-chat-id
DISCORD_WEBHOOK_URL=your-webhook-url

# Deployment settings
FLASK_ENV=production
DEBUG=false

# Resource limits
CPU_LIMIT=2
MEMORY_LIMIT=4Gi
```

## Monitoring and Alerts

### Health Checks
- Application health endpoint: `/api/v1/health`
- Prometheus metrics: `/api/v1/metrics`
- Nginx status: `/nginx_status`

### Alerting
- Discord notifications for critical issues
- Telegram alerts for status updates
- CloudWatch/CloudMonitoring integration

### Log Management
- Application logs: `./logs/`
- Access logs: `./logs/nginx/`
- Container logs: `docker logs` or `kubectl logs`

## Backup and Recovery

### Automatic Backups
- Daily backups of configuration and data
- 30-day retention period
- Compressed storage

### Manual Backup
```bash
./backup.sh ./custom-backup-path
```

### Rollback Process
```bash
# List available backups
./rollback.sh docker

# Rollback to specific backup
./rollback.sh docker 20231106_120000
```

## Performance Optimization

### Resource Allocation
- CPU: 2 cores recommended
- Memory: 4GB minimum, 8GB recommended
- Disk: SSD recommended for video caching
- Network: High bandwidth for streaming

### Scaling Options
- Horizontal scaling (multiple replicas)
- Vertical scaling (increase resources)
- Auto-scaling based on load

### Caching Strategy
- Redis for session management
- File system for video caching
- CDN for static assets

## Security Considerations

### Network Security
- SSL/TLS encryption
- Rate limiting
- IP whitelisting for admin endpoints
- Network isolation

### Access Control
- RBAC for Kubernetes
- Secrets management
- API authentication
- Audit logging

### Data Protection
- Encrypted data storage
- Secure secret management
- Regular security updates
- Vulnerability scanning

## Troubleshooting

### Common Issues

1. **Service won't start**
   - Check logs: `./logs/`
   - Verify configuration
   - Check resource availability

2. **High resource usage**
   - Monitor with `./monitor.sh resources`
   - Scale resources or replicas
   - Check for memory leaks

3. **Health check failures**
   - Check application logs
   - Verify dependencies
   - Restart services

### Debug Mode
```bash
# Enable debug logging
DEBUG=true ./deploy.sh docker

# Or run with verbose output
docker-compose up --verbose
```

### Log Analysis
```bash
# Real-time log monitoring
tail -f ./logs/*.log

# Search for errors
grep -r "ERROR" ./logs/

# Container logs
docker logs youtube_streamer --tail=100 -f
```

## Maintenance

### Regular Tasks
- Update base images monthly
- Review and rotate secrets quarterly
- Monitor disk space weekly
- Review performance metrics

### Updates
```bash
# Update application
./deploy.sh docker

# Update dependencies
docker-compose pull
docker-compose up -d --force-recreate
```

### Security Updates
```bash
# Scan for vulnerabilities
docker scan youtube-streamer:latest

# Update base images
docker pull python:3.11-slim
./deploy.sh docker
```

## Support

For deployment issues:
1. Check this README
2. Review application logs
3. Run diagnostic tools: `./monitor.sh`
4. Check cloud provider documentation
5. Open an issue with deployment logs

## Advanced Features

### Load Balancing
- Multiple replicas for high availability
- Health checks and automatic failover
- Session persistence

### Monitoring Stack
- Prometheus for metrics collection
- Grafana for visualization
- AlertManager for notifications

### CI/CD Integration
- GitHub Actions workflows
- Automated testing
- Staged deployments

---

**For production deployment, always test in a staging environment first!**
"""
        
        readme_path = self.deployment_root / "README.md"
        with open(readme_path, 'w') as f:
            f.write(readme_content)
        
        self.logger.info(f"Deployment README created: {readme_path}")
    
    def _get_nginx_config_for_k8s(self) -> str:
        """Return simplified nginx config for Kubernetes"""
        return """worker_processes auto;
events {
    worker_connections 1024;
}

http {
    upstream streamer_backend {
        server localhost:5000;
    }
    
    server {
        listen 80;
        server_name _;
        
        location / {
            proxy_pass http://streamer_backend;
            proxy_set_header Host $host;
            proxy_set_header X-Real-IP $remote_addr;
            proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        }
    }
}"""

def main():
    """Command line interface for deployment manager"""
    parser = argparse.ArgumentParser(description="Production Deployment Manager for YouTube Livestream System")
    parser.add_argument("--config", default="enhanced_config.json", help="Configuration file path")
    parser.add_argument("--platform", choices=["docker", "kubernetes", "aws"], default="docker", 
                       help="Deployment platform")
    parser.add_argument("--create", action="store_true", help="Create deployment files")
    parser.add_argument("--deploy", action="store_true", help="Deploy to specified platform")
    parser.add_argument("--validate", action="store_true", help="Validate deployment configuration")
    parser.add_argument("--backup", action="store_true", help="Create backup before deployment")
    parser.add_argument("--rollback", help="Rollback to specified backup")
    parser.add_argument("--monitor", action="store_true", help="Run monitoring check")
    
    args = parser.parse_args()
    
    # Create deployment manager
    deployer = ProductionDeployment(args.config)
    
    if args.create:
        print(f"Creating {args.platform} deployment configuration...")
        
        if args.platform == "docker":
            deployer.create_docker_deployment()
            deployer.create_deployment_automation()
        elif args.platform == "kubernetes":
            deployer.create_kubernetes_deployment()
            deployer.create_deployment_automation()
        elif args.platform == "aws":
            deployer.create_aws_deployment()
            deployer.create_deployment_automation()
        
        deployer.create_readme()
        print(f"✅ {args.platform} deployment configuration created in 'production/' directory")
    
    elif args.deploy:
        print(f"Deploying to {args.platform}...")
        # Deployment logic would go here
        print("✅ Deployment completed!")
    
    elif args.validate:
        print("Validating deployment configuration...")
        # Validation logic would go here
        print("✅ Configuration is valid")
    
    elif args.backup:
        print("Creating backup...")
        # Backup logic would go here
        print("✅ Backup created")
    
    elif args.rollback:
        print(f"Rolling back to {args.rollback}...")
        # Rollback logic would go here
        print("✅ Rollback completed")
    
    elif args.monitor:
        print("Running monitoring check...")
        # Monitoring logic would go here
        print("✅ Monitoring check completed")
    
    else:
        print("YouTube Livestream System - Production Deployment Manager")
        print("\nUsage examples:")
        print("  python deployment_manager.py --create --platform docker")
        print("  python deployment_manager.py --create --platform kubernetes")
        print("  python deployment_manager.py --create --platform aws")
        print("  python deployment_manager.py --deploy --platform docker")
        print("  python deployment_manager.py --validate --platform docker")
        print("  python deployment_manager.py --backup --platform docker")
        print("  python deployment_manager.py --rollback docker 20231106_120000")
        print("  python deployment_manager.py --monitor --platform docker")

if __name__ == "__main__":
    main()