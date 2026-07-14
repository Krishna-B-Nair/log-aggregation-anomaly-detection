import os
import sqlite3
import logging
from typing import Any
from flask import Flask, request, jsonify

from db.init import DB_PATH
from db.repository import (
    get_logs_filtered,
    get_anomalies_filtered,
    get_total_logs_count,
    get_severity_breakdown,
    get_top_error_endpoints,
    get_top_source_ips,
    get_alert_rules,
    insert_alert_rule,
    delete_alert_rule,
)
from db.ingestion import get_ingestion_runs
from parser.orchestrator import process_file

logger = logging.getLogger(__name__)

def get_db_connection() -> sqlite3.Connection:
    """Provides a fresh database connection for a request."""
    return sqlite3.connect(DB_PATH)

def create_app() -> Flask:
    """Application factory for the Flask API."""
    app = Flask(__name__)
    app.config['JSON_SORT_KEYS'] = False
    app.config["API_KEY"] = os.getenv(
    "API_KEY",
    "super-secret-viva-key"
)
    @app.before_request
    def require_api_key():
        protected = {
            "get_stats_summary",
            "list_rules",
            "create_rule",
            "delete_rule"
        }

        if request.endpoint in protected:
            api_key = request.headers.get("X-API-Key")

            if api_key != app.config["API_KEY"]:
                return jsonify({
                "status": "error",
                "message": "Unauthorized"
            }), 401

    @app.route('/logs', methods=['GET'])
    def query_logs() -> Any:
        """GET /logs filters: severity, source_ip, start_time, end_time, format, status_code"""
        severity = request.args.get('severity')
        source_ip = request.args.get('source_ip')
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        format_type = request.args.get('format')
        status_code = request.args.get('status_code', type=int)
        limit = request.args.get('limit', default=100, type=int)

        try:
            with get_db_connection() as conn:
                logs = get_logs_filtered(
                    conn, severity, source_ip, start_time, end_time, format_type, status_code, limit
                )
            return jsonify({"status": "success", "count": len(logs), "data": logs}), 200
        except Exception as e:
            logger.error("Error querying logs: %s", e)
            return jsonify({"status": "error", "message": "Internal server error"}), 500

    @app.route('/anomalies', methods=['GET'])
    def query_anomalies() -> Any:
        """GET /anomalies filters: severity, start_time, end_time"""
        severity = request.args.get('severity')
        start_time = request.args.get('start_time')
        end_time = request.args.get('end_time')
        limit = request.args.get('limit', default=100, type=int)

        try:
            with get_db_connection() as conn:
                anomalies = get_anomalies_filtered(conn, severity, start_time, end_time, limit)
            return jsonify({"status": "success", "count": len(anomalies), "data": anomalies}), 200
        except Exception as e:
            logger.error("Error querying anomalies: %s", e)
            return jsonify({"status": "error", "message": "Internal server error"}), 500

    @app.route('/ingestion/runs', methods=['GET'])
    def query_ingestion_runs() -> Any:
        """GET /ingestion/runs list all parse runs with stats"""
        limit = request.args.get('limit', default=100, type=int)
        try:
            with get_db_connection() as conn:
                runs = get_ingestion_runs(conn, limit)
            return jsonify({"status": "success", "count": len(runs), "data": runs}), 200
        except Exception as e:
            logger.error("Error querying runs: %s", e)
            return jsonify({"status": "error", "message": "Internal server error"}), 500

    @app.route('/ingest', methods=['POST'])
    def trigger_ingest() -> Any:
        """POST /ingest triggers manual ingestion of a file by path"""
        data = request.get_json()
        
        if not data or 'file_path' not in data:
            return jsonify({"status": "error", "message": "Missing 'file_path' in JSON body"}), 400
            
        file_path = data['file_path']
        
        if not os.path.exists(file_path):
            return jsonify({"status": "error", "message": f"File not found: {file_path}"}), 404
            
        try:
            # Synchronous processing for Day 10 spec
            process_file(file_path)
            return jsonify({
                "status": "success", 
                "message": f"Successfully ingested {file_path}"
            }), 201
        except Exception as e:
            logger.error("Error during manual ingestion: %s", e)
            return jsonify({"status": "error", "message": "Ingestion failed"}), 500
    @app.route('/stats/summary', methods=['GET'])

    def get_stats_summary() -> Any:

        """GET /stats/summary returns aggregated log statistics."""

        try:

            with get_db_connection() as conn:

                total = get_total_logs_count(conn)

                severity_breakdown = get_severity_breakdown(conn)

                top_errors = get_top_error_endpoints(conn)

                top_ips = get_top_source_ips(conn)

                

            return jsonify({

                "status": "success",

                "data": {

                    "total_logs": total,

                    "severity_breakdown": severity_breakdown,

                    "top_error_endpoints": top_errors,

                    "top_source_ips": top_ips

                }

            }), 200

        except Exception as e:

            logger.error("Error fetching stats: %s", e)

            return jsonify({"status": "error", "message": "Internal server error"}), 500
        

    @app.route('/rules', methods=['GET'])
    def list_rules() -> Any:
        """GET /rules fetches all active alert rules."""
        try:
            with get_db_connection() as conn:
                rules = get_alert_rules(conn)
            return jsonify({"status": "success", "count": len(rules), "data": rules}), 200
        except Exception as e:
            logger.error("Error fetching rules: %s", e)
            return jsonify({"status": "error", "message": "Internal server error"}), 500
    

    @app.route('/rules', methods=['POST'])
    def create_rule() -> Any:
        """POST /rules creates a new alert rule."""
        data = request.get_json()
        required = ['name', 'description','condition_type', 'threshold', 'window_mins', 'severity']
        
        if not data or not all(k in data for k in required):
            return jsonify({"status": "error", "message": f"Missing required fields. Needed: {required}"}), 400
        
        try:
            with get_db_connection() as conn:
                rule_id = insert_alert_rule(
                    conn, data['name'], data['description'], 
                    data['condition_type'], data['threshold'], 
                    data['window_mins'], data['severity'],
                    data.get('cooldown_mins', 5)
                )
                conn.commit()
            return jsonify({"status": "success", "message": "Rule created", "rule_id": rule_id}), 201
        except Exception as e:
            logger.error("Error creating rule: %s", e)
            return jsonify({"status": "error", "message": "Internal server error"}), 500
        

    @app.route('/rules/<int:rule_id>', methods=['DELETE'])
    def delete_rule(rule_id: int) -> Any:
        """DELETE /rules/<id> removes a specific alert rule."""
        try:
            with get_db_connection() as conn:
                deleted = delete_alert_rule(conn, rule_id)
                conn.commit()
                
            if deleted:
                return jsonify({"status": "success", "message": f"Rule {rule_id} deleted"}), 200
            else:
                return jsonify({"status": "error", "message": f"Rule {rule_id} not found"}), 404
        except Exception as e:
            logger.error("Error deleting rule: %s", e)
            return jsonify({"status": "error", "message": "Internal server error"}), 500


    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=False)
