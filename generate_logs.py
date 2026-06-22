### `generate_logs.py`

import os
import random
import datetime
from pathlib import Path

OUTPUT_DIR = Path("sample_logs")
OUTPUT_DIR.mkdir(parents=True, exist_ok=True)

IPS = ["192.168.1.10", "10.0.0.5", "172.16.0.42", "192.168.1.50", "8.8.8.8"]
METHODS = ["GET", "POST", "PUT", "DELETE"]
PATHS = ["/api/v1/users", "/checkout", "/login", "/dashboard", "/static/style.css"]
STATUS_CODES = [200, 200, 200, 201, 400, 401, 403, 404, 500, 502, 503]
AGENTS = ["Mozilla/5.0", "curl/7.81.0", "PostmanRuntime/7.28.4"]
LEVELS = ["DEBUG", "INFO", "INFO", "WARN", "ERROR", "CRITICAL"]
MODULES = ["db.connection", "auth.service", "api.router", "core.engine"]

def generate_apache_logs(count: int) -> list[str]:
    """Generate realistic Apache combined logs."""
    logs = []
    current_time = datetime.datetime.now()
    for _ in range(count):
        ip = random.choice(IPS)
        timestamp = current_time.strftime("%d/%b/%Y:%H:%M:%S +0530")
        method = random.choice(METHODS)
        path = random.choice(PATHS)
        status = random.choice(STATUS_CODES)
        size = random.randint(200, 5000)
        agent = random.choice(AGENTS)
        
        log = f'{ip} - - [{timestamp}] "{method} {path} HTTP/1.1" {status} {size} "-" "{agent}"\n'
        logs.append(log)
        current_time -= datetime.timedelta(seconds=random.randint(1, 60))
    return logs

def generate_nginx_logs(count: int) -> list[str]:
    """Generate Nginx access logs with request/upstream times."""
    logs = []
    current_time = datetime.datetime.now()
    for _ in range(count):
        ip = random.choice(IPS)
        timestamp = current_time.strftime("%d/%b/%Y:%H:%M:%S +0530")
        method = random.choice(METHODS)
        path = random.choice(PATHS)
        status = random.choice(STATUS_CODES)
        size = random.randint(100, 10000)
        agent = random.choice(AGENTS)
        rt = round(random.uniform(0.01, 1.5), 3)
        uct = round(random.uniform(0.005, 0.5), 3)
        
        log = f'{ip} - - [{timestamp}] "{method} {path} HTTP/2.0" {status} {size} "-" "{agent}" rt={rt} uct={uct}\n'
        logs.append(log)
        current_time -= datetime.timedelta(seconds=random.randint(1, 30))
    return logs

def generate_app_logs(count: int) -> list[str]:
    """Generate custom multiline application logs."""
    logs = []
    current_time = datetime.datetime.now()
    for _ in range(count):
        timestamp = current_time.strftime("%Y-%m-%d %H:%M:%S,%f")[:23]
        level = random.choice(LEVELS)
        module = random.choice(MODULES)
        thread = f"Thread-{random.randint(1, 10)}"
        
        message = f"Processed request successfully."
        if level in ("ERROR", "CRITICAL"):
            message = "Operation failed.\nTraceback (most recent call last):\n  File \"main.py\", line 42, in <module>\nValueError: invalid input"
            
        log = f'{timestamp} [{level}] [{thread}] {module} - {message}\n'
        logs.append(log)
        current_time -= datetime.timedelta(seconds=random.uniform(0.1, 5.0))
    return logs

def write_logs(filename: str, logs: list[str]) -> None:
    """Write generated log lines to a file."""
    path = OUTPUT_DIR / filename
    with open(path, "w") as f:
        # Reverse to simulate chronological order
        f.writelines(reversed(logs))
    print(f"Generated {len(logs)} entries in {path}")

def main():
    """Main execution entry point."""
    print("Generating sample logs...")
    write_logs("apache_sample.log", generate_apache_logs(200))
    write_logs("nginx_sample.log", generate_nginx_logs(200))
    write_logs("app_sample.log", generate_app_logs(200))
    print("Log generation complete.")

if __name__ == "__main__":
    main()