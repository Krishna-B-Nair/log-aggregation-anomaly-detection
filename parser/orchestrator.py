import logging
import sqlite3

from pathlib import Path
from typing import Optional

from parser.base_parser import BaseParser
from parser.apache_parser import ApacheParser
from parser.nginx_parser import NginxParser
from parser.app_parser import AppParser
from parser.validator import LogValidator

from db.repository import insert_entry
from db.ingestion import start_run, update_run_stats
from db.init import DB_PATH

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s"
)

logger = logging.getLogger(__name__)


def detect_parser(file_path: Path) -> Optional[BaseParser]:
    parsers = [ApacheParser(), NginxParser(), AppParser()]

    try:
        # Added errors="replace" to handle corrupt/binary entries without crashing
        with file_path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                line = line.strip()

                if not line:
                    continue

                for parser in parsers:
                    if parser.can_parse(line):
                        logger.info(
                            f"Auto-detected format using "
                            f"{parser.__class__.__name__} "
                            f"for {file_path.name}"
                        )
                        return parser

                break

            

    except Exception as e:
        logger.error(
            f"Failed to read {file_path} "
            f"for format detection: {e}"
        )

    return None


def process_file(file_path: str | Path) -> None:
    """
    Orchestrates the reading, parsing, validation, and database storage of a log file.
    Tracks ingestion metadata.
    """
    path = Path(file_path)

    if not path.exists():
        logger.error(f"File not found: {path}")
        return

    # Edge Case Fix: Prevent empty files from creating phantom ingestion runs
    if path.stat().st_size == 0:
        logger.warning(f"File {path.name} is empty. Skipping ingestion.")
        return

    conn = sqlite3.connect(DB_PATH)

    try:
        # Edge Case Fix: Prevent duplicate file ingestion
        cursor = conn.cursor()
        cursor.execute("SELECT id FROM ingestion_runs WHERE file_name = ?", (path.name,))
        if cursor.fetchone():
            logger.warning(f"File {path.name} has already been ingested. Skipping.")
            return

        run_id = start_run(conn, path.name)
        logger.info(f"Starting ingestion for {path.name}")

        parser = detect_parser(path)

        if not parser:
            logger.warning(
                f"Could not determine log format for {path.name}. Skipping."
            )
            update_run_stats(conn, run_id, 0, 1)
            conn.commit()
            return

        parsed_count = 0
        error_count = 0

        # Added errors="replace" for resilient reading of corrupted files
        with path.open("r", encoding="utf-8", errors="replace") as f:
            for line in f:
                raw_entry = parser.parse_line(line)
                
                if raw_entry:
                    entry = LogValidator.validate_and_normalize(raw_entry)
                    if entry:
                        insert_entry(conn, run_id, entry)
                        parsed_count += 1
                    else:
                        error_count += 1
                else:
                    error_count += 1

        flushed_entry = parser.flush()

        if flushed_entry:
            valid_flushed = LogValidator.validate_and_normalize(flushed_entry)
            if valid_flushed:
                insert_entry(conn, run_id, valid_flushed)
                parsed_count += 1
            else:
                error_count += 1

        update_run_stats(
            conn,
            run_id,
            parsed_count,
            error_count
        )

        conn.commit()

        logger.info(
            f"Completed {path.name}: "
            f"{parsed_count} parsed, {error_count} errors."
        )

    except Exception as e:
        logger.error(
            f"Critical error processing {path.name}: {e}"
        )
        try:
            update_run_stats(conn, run_id, parsed_count, error_count + 1)
            conn.commit()
        except Exception:
            pass

    finally:
        conn.close()