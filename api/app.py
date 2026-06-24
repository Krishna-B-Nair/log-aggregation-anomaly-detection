import os
import sqlite3
import logging
from typing import Any
from flask import Flask, request, jsonify

from db.init import DB_PATH
from db.repository import get_logs_filtered, get_anomalies_filtered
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

    return app

if __name__ == '__main__':
    app = create_app()
    app.run(host='0.0.0.0', port=5000, debug=False)