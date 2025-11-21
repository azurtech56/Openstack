"""
Configuration du Portail Cloud Unifié - POC BITS
"""

import os
from dotenv import load_dotenv

# Charger les variables d'environnement
load_dotenv()

class Config:
    """Configuration générale"""
    SECRET_KEY = os.getenv('SECRET_KEY', 'dev-secret-key-change-in-production')
    DEBUG = os.getenv('DEBUG', 'False') == 'True'
    HOST = os.getenv('HOST', '127.0.0.1')
    PORT = int(os.getenv('PORT', 5000))

    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', '/var/www/portail/data/resources.db')

class OpenStackConfig:
    """Configuration OpenStack"""
    AUTH_URL = os.getenv('OS_AUTH_URL', 'http://controller:5000/v3')
    USERNAME = os.getenv('OS_USERNAME', 'admin')
    PASSWORD = os.getenv('OS_PASSWORD')
    if not PASSWORD:
        raise ValueError("CRITICAL: OS_PASSWORD environment variable must be set!")
    PROJECT_NAME = os.getenv('OS_PROJECT_NAME', 'admin')
    PROJECT_DOMAIN = os.getenv('OS_PROJECT_DOMAIN_NAME', 'Default')
    USER_DOMAIN = os.getenv('OS_USER_DOMAIN_NAME', 'Default')
    IDENTITY_API_VERSION = '3'

    # Network
    NETWORK_NAME = os.getenv('OS_NETWORK_NAME', 'provider')
    SECURITY_GROUP = os.getenv('OS_SECURITY_GROUP', 'default')

    # Image
    IMAGE_NAME = os.getenv('OS_IMAGE_NAME', 'Debian-13')

    # CLI
    CMD_PATH = '/usr/bin/openstack'

class KubernetesConfig:
    """Configuration Kubernetes"""
    KUBECONFIG = os.getenv('KUBECONFIG', os.path.expanduser('~/.kube/config'))
    CMD_PATH = '/usr/bin/kubectl'

    # Namespaces
    NAMESPACES = {
        'poc': 'POC BITS',
        'production': 'Production',
        'staging': 'Staging'
    }

    # Default namespace
    DEFAULT_NAMESPACE = 'poc'

class VMTemplates:
    """Templates de VMs"""
    TEMPLATES = {
        'small': {
            'flavor': 'small',
            'vcpu': 1,
            'ram': '1 GB',
            'disk': '10 GB',
            'description': 'Petit serveur'
        },
        'medium': {
            'flavor': 'medium',
            'vcpu': 2,
            'ram': '2 GB',
            'disk': '20 GB',
            'description': 'Serveur standard'
        },
        'large': {
            'flavor': 'large',
            'vcpu': 4,
            'ram': '4 GB',
            'disk': '40 GB',
            'description': 'Serveur puissant'
        }
    }

    DEFAULT_TEMPLATE = 'medium'

class ContainerTemplates:
    """Templates de conteneurs populaires"""
    TEMPLATES = {
        'nginx': {
            'image': 'nginx:latest',
            'description': 'Web server Nginx',
            'replicas': 3
        },
        'postgresql': {
            'image': 'postgres:15',
            'description': 'Base de données PostgreSQL',
            'replicas': 1
        },
        'redis': {
            'image': 'redis:7',
            'description': 'Cache Redis',
            'replicas': 1
        },
        'mysql': {
            'image': 'mysql:8',
            'description': 'Base de données MySQL',
            'replicas': 1
        },
        'mongo': {
            'image': 'mongo:latest',
            'description': 'Base de données MongoDB',
            'replicas': 1
        },
        'custom': {
            'image': 'custom:latest',
            'description': 'Image personnalisée',
            'replicas': 1
        }
    }

class LoggingConfig:
    """Configuration du logging"""
    LOG_LEVEL = os.getenv('LOG_LEVEL', 'INFO')
    LOG_FILE = os.getenv('LOG_FILE', '/var/log/portail/app.log')

    import logging
    LOGGING = {
        'version': 1,
        'disable_existing_loggers': False,
        'formatters': {
            'standard': {
                'format': '%(asctime)s [%(levelname)s] %(name)s: %(message)s'
            },
        },
        'handlers': {
            'default': {
                'level': LOG_LEVEL,
                'class': 'logging.FileHandler',
                'filename': LOG_FILE,
                'formatter': 'standard',
            },
        },
        'loggers': {
            '': {
                'handlers': ['default'],
                'level': LOG_LEVEL,
                'propagate': True
            }
        }
    }

# Configuration d'environnement
class DevelopmentConfig(Config):
    """Configuration de développement"""
    DEBUG = True
    TESTING = False

class ProductionConfig(Config):
    """Configuration de production"""
    DEBUG = False
    TESTING = False
    # En production, utiliser des certificats SSL
    SECRET_KEY = os.getenv('SECRET_KEY')
    if not SECRET_KEY:
        raise ValueError("SECRET_KEY doit être défini en production!")

class TestingConfig(Config):
    """Configuration de test"""
    DEBUG = True
    TESTING = True
    DATABASE_PATH = '/tmp/test_resources.db'

# Sélectionner la configuration
env = os.getenv('FLASK_ENV', 'development')
if env == 'production':
    current_config = ProductionConfig()
elif env == 'testing':
    current_config = TestingConfig()
else:
    current_config = DevelopmentConfig()
