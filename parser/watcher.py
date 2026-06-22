import time
import logging
from pathlib import Path
from watchdog.observers import Observer
from watchdog.events import FileSystemEventHandler

from parser.orchestrator import process_file

logging.basicConfig(level=logging.INFO, format="%(asctime)s [%(levelname)s] %(message)s")
logger = logging.getLogger(__name__)

class LogDirectoryEventHandler(FileSystemEventHandler):
    """
    Watches for new .log files dropped into the target directory.
    """
    def on_created(self, event) -> None:
        if event.is_directory:
            return
        
        path = Path(event.src_path)
        if path.suffix == '.log':
            logger.info(f"New log file detected: {path.name}")
            # Brief pause to ensure the OS has finished writing the file chunk
            time.sleep(0.5)
            process_file(path)

def start_watching(directory: str | Path) -> None:
    """
    Initializes and starts the watchdog observer on the specified directory.
    """
    path = Path(directory)
    if not path.exists():
        logger.info(f"Directory {path} does not exist. Creating it.")
        path.mkdir(parents=True, exist_ok=True)

    event_handler = LogDirectoryEventHandler()
    observer = Observer()
    observer.schedule(event_handler, str(path.absolute()), recursive=False)
    
    observer.start()
    logger.info(f"Watching for log files in {path.absolute()}...")
    
    try:
        while True:
            time.sleep(1)
    except KeyboardInterrupt:
        logger.info("Stopping directory watcher...")
        observer.stop()
    
    observer.join()

if __name__ == "__main__":
    import sys
    target_dir = sys.argv[1] if len(sys.argv) > 1 else "sample_logs"
    start_watching(target_dir)