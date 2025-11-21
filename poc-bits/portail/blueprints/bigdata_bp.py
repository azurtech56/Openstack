#!/usr/bin/env python3
"""
Big Data Platform - Flask Blueprint
Handles web UI routes for the Big Data dashboard (Phase 4.3)
"""

from flask import Blueprint, render_template, redirect, url_for, session, request, jsonify
import logging

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create blueprint
bigdata_bp = Blueprint(
    'bigdata',
    __name__,
    url_prefix='/bigdata',
    template_folder='../templates',
    static_folder='../static'
)


# ============================================
# Authentication Check
# ============================================

def check_bigdata_access():
    """
    Verify user has access to Big Data platform
    Can be extended for RBAC
    """
    # For now, allow all authenticated users
    # In production, check specific roles/permissions
    return True


# ============================================
# Routes
# ============================================

@bigdata_bp.route('/', methods=['GET'])
def dashboard():
    """
    Main Big Data dashboard page
    """
    if not check_bigdata_access():
        return redirect(url_for('login'))

    logger.info(f"User accessing Big Data dashboard")

    return render_template('bigdata_dashboard.html')


@bigdata_bp.route('/overview', methods=['GET'])
def overview():
    """
    Redirect to main dashboard
    """
    return redirect(url_for('bigdata.dashboard'))


@bigdata_bp.route('/files', methods=['GET'])
def files_page():
    """
    Dedicated files page
    """
    if not check_bigdata_access():
        return redirect(url_for('login'))

    return render_template('bigdata_dashboard.html')


@bigdata_bp.route('/jobs', methods=['GET'])
def jobs_page():
    """
    Dedicated jobs page
    """
    if not check_bigdata_access():
        return redirect(url_for('login'))

    return render_template('bigdata_dashboard.html')


@bigdata_bp.route('/upload', methods=['GET'])
def upload_page():
    """
    Dedicated upload page
    """
    if not check_bigdata_access():
        return redirect(url_for('login'))

    return render_template('bigdata_dashboard.html')


@bigdata_bp.route('/monitoring', methods=['GET'])
def monitoring_page():
    """
    Dedicated monitoring page
    """
    if not check_bigdata_access():
        return redirect(url_for('login'))

    return render_template('bigdata_dashboard.html')


# ============================================
# API Helper Routes (optional, for data pre-loading)
# ============================================

@bigdata_bp.route('/api/dashboard-info', methods=['GET'])
def dashboard_info():
    """
    Get dashboard initialization data
    Useful for server-side rendering of initial state
    """
    return jsonify({
        'status': 'success',
        'namespace': 'big-data',
        'api_base': '/api/v1/spark',
        'features': {
            'upload': True,
            'wordcount': True,
            'etl': True,
            'analysis': True,
            'file_browser': True,
            'monitoring': True
        }
    })


# ============================================
# Error Handlers
# ============================================

@bigdata_bp.errorhandler(404)
def not_found(error):
    """
    Handle 404 errors
    """
    return jsonify({
        'status': 'error',
        'message': 'Resource not found'
    }), 404


@bigdata_bp.errorhandler(500)
def server_error(error):
    """
    Handle 500 errors
    """
    logger.error(f"Server error: {error}")
    return jsonify({
        'status': 'error',
        'message': 'Internal server error'
    }), 500


# ============================================
# Registration Function
# ============================================

def register_bigdata_blueprint(app):
    """
    Register the Big Data blueprint with Flask app

    Usage in main app.py:
        from blueprints.bigdata_bp import register_bigdata_blueprint
        register_bigdata_blueprint(app)
    """
    app.register_blueprint(bigdata_bp)
    logger.info("Big Data Blueprint registered successfully")
