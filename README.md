# Log Analyzer & Anomaly Flagging Pipeline

A production-inspired backend system for ingesting, parsing, validating, storing, querying, and analyzing structured log data from multiple sources.

The pipeline supports **Apache**, **Nginx**, and **custom application** log formats through an extensible parser architecture. Incoming logs are automatically identified, normalized into a common schema, stored in SQLite, analyzed using configurable sliding-window detection rules, and made accessible through both a **Flask REST API** and a **Command Line Interface (CLI)**.

Designed with modularity and extensibility in mind, the project demonstrates common backend engineering practices including layered architecture, object-oriented design, repository-based data access, defensive programming, automated testing, and configurable rule-driven anomaly detection.

Whether used as a lightweight log analysis tool or as a reference implementation for backend system design, the project provides a clean foundation that can be extended with additional parsers, databases, monitoring integrations, or streaming platforms.

---

## Key Features

- Automatic log format detection
- Multi-format log parsing (Apache, Nginx, Application)
- Sliding-window anomaly detection
- Configurable alert rules
- REST API built with Flask
- Command-line interface using argparse
- SQLite-backed storage with repository pattern
- Unit and integration testing

# Table of Contents

- Features
- System Architecture
- Technology Stack
- Project Structure
- Getting Started
- CLI Usage
- REST API
- Testing
- Design Decisions
- Challenges
- Future Improvements
- Author

---

# Features

## Multi-format Log Parsing

Supports three different production-style log formats:

- Apache Access Logs
- Nginx Access Logs
- Custom Application Logs

Each format is handled through its own parser implementation while sharing a common abstract base class for extensibility.

---

## Automatic Log Format Detection

Instead of requiring the user to specify the parser manually, the orchestrator automatically identifies the incoming log format and routes it to the correct parser.

```
Incoming Log File
        │
        ▼
Parser Orchestrator
        │
 ┌──────┼─────────┐
 ▼      ▼         ▼

Apache Nginx App Parser
```

---

## Object-Oriented Parser Architecture

The parsing layer follows OOP principles.

```
BaseParser
     ▲
     │
 ┌───┼──────────┐
 │   │          │

ApacheParser
NginxParser
AppParser
```

Benefits:

- Easy to extend
- Cleaner code
- Parser-specific validation
- Better maintainability

---

## Log Validation & Normalization

Before insertion into the database, every parsed log entry is validated.

Examples include:

- Timestamp normalization
- IP address validation
- HTTP status code validation
- Missing field detection
- Malformed log handling

Invalid entries do not crash the pipeline and are tracked through ingestion metadata.

---

## SQLite Storage Engine

Parsed logs are normalized and stored in SQLite.

Core database tables include:

- `log_entries`
- `anomalies`
- `alert_rules`
- `ingestion_runs`

The schema includes indexes and foreign-key relationships for efficient querying and maintainability.

---

## Sliding Window Anomaly Detection

The detection engine continuously evaluates logs over configurable time windows.

Supported anomaly types include:

- Error spikes
- HTTP 5xx surges
- IP flooding

Each anomaly is stored with its:

- Severity
- Description
- Detection timestamp
- Rule ID

---

## Configurable Alert Rules

Alert rules are stored inside the database rather than hard-coded.

Each rule defines:

- Threshold
- Window size
- Severity
- Cooldown period
- Rule type

This makes the detection engine flexible and easy to modify without changing application code.

---

## Flask REST API

A lightweight REST API provides programmatic access to:

- Parsed logs
- Anomalies
- Statistics
- Alert rules
- Ingestion history

Sensitive endpoints are protected using API Key authentication.

---

## Command Line Interface

The CLI allows operations teams to interact with the system directly from the terminal.

Available commands include:

- ingest
- query
- anomalies
- stats
- rules

Output is displayed using clean tabular formatting via the `tabulate` library.

---

## Ingestion Tracking

Every ingestion run records:

- File name
- Parse timestamp
- Number of parsed records
- Number of parsing errors

This provides traceability and simplifies debugging.

---

## Automated Testing

The project includes both unit and integration tests.

Testing covers:

- Database layer
- Parser correctness
- Repository functions
- End-to-end ingestion pipeline

---

# System Architecture

```
                        +----------------------+
                        |   Log Files (.log)   |
                        +----------+-----------+
                                   |
                                   |
                                   ▼
                    +------------------------------+
                    |      Watchdog Monitor        |
                    +--------------+---------------+
                                   |
                                   ▼
                    +------------------------------+
                    |     Parser Orchestrator      |
                    +--------------+---------------+
                                   |
             +---------------------+----------------------+
             |                     |                      |
             ▼                     ▼                      ▼

      Apache Parser         Nginx Parser         App Parser

             \_____________________|_____________________/

                                   |
                                   ▼
                      Validation & Normalization

                                   |
                                   ▼

                          SQLite Database

        +---------------------+----------------------+
        |                     |                      |
        ▼                     ▼                      ▼

 Alert Rules         Ingestion History        Log Entries

                                   |
                                   ▼

                      Sliding Window Detector

                                   |
                                   ▼

                          Detected Anomalies

          +------------------------+---------------------+
          |                                              |
          ▼                                              ▼

      Flask REST API                              CLI Interface

```

A Mermaid version of this architecture is available in:

```
docs/architecture.mermaid
```

---

# Technology Stack

| Category | Technology |
|----------|------------|
| Language | Python 3.12 |
| REST API | Flask |
| Database | SQLite |
| Parsing | Python Regular Expressions |
| CLI | argparse |
| Table Formatting | tabulate |
| File Monitoring | watchdog |
| Testing | unittest |
| Environment Variables | python-dotenv |

---

# Project Structure

```
log-analyzer-pipeline/
│
├── api/
│   └── app.py
│
├── cli/
│   └── main.py
│
├── db/
│   ├── init.py
│   ├── repository.py
│   └── ingestion.py
│
├── detector/
│   ├── sliding_window.py
│   └── rule_engine.py
│
├── parser/
│   ├── base_parser.py
│   ├── apache_parser.py
│   ├── nginx_parser.py
│   ├── app_parser.py
│   ├── validator.py
│   └── orchestrator.py
│
├── sample_logs/
│   ├── apache_sample.log
│   ├── nginx_sample.log
│   └── app_sample.log
│
├── tests/
│
├── docs/
│   ├── architecture.mermaid
│
├── generate_logs.py
│
├── requirements.txt
│
└── README.md
```

---

# Getting Started

The following sections explain how to install, configure, and run the project.
# Getting Started

## Prerequisites

Before running the project, ensure the following are installed:

* Python 3.12 or above
* pip
* Git (optional)
* PowerShell (Windows)

---

# Installation

## 1. Clone the Repository

```powershell
git clone <repository-url>
cd log-analyzer-pipeline
```

If you already have the project locally, navigate to the project folder.

```powershell
cd log-analyzer-pipeline
```

---

## 2. Create a Virtual Environment

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate
```

---

## 3. Install Dependencies

```powershell
pip install -r requirements.txt
```

The project uses the following packages:

* Flask
* watchdog
* python-dotenv
* tabulate

---

## 4. Initialize the Database

Run the database initialization module.

```powershell
python -m db.init
```

This creates all required database tables including:

* log_entries
* anomalies
* alert_rules
* ingestion_runs

---

## 5. Configure the API Key

The API protects administrative endpoints using a simple API key.

PowerShell

```powershell
$env:API_KEY="change-me"
```

If no environment variable is provided, the application automatically uses the default key shown above.

---

## 6. Start the Flask Server

```powershell
python -m api.app
```

The API starts on

```
http://localhost:5000
```

---

# Sample Log Files

The repository contains sample log files for testing.

```
sample_logs/

apache_sample.log

nginx_sample.log

app_sample.log
```

You can also generate additional log files using

```powershell
python generate_logs.py
```

---

# Command Line Interface (CLI)

The project includes a terminal-based CLI built using Python's `argparse`.

All commands are executed using

```powershell
python -m cli.main
```

---

## 1. Ingest a Log File

Custom Application Logs

```powershell
python -m cli.main ingest --file sample_logs\app_sample.log
```

Apache Logs

```powershell
python -m cli.main ingest --file sample_logs\apache_sample.log
```

Nginx Logs

```powershell
python -m cli.main ingest --file sample_logs\nginx_sample.log
```

The parser automatically detects the log format, validates entries, stores them in SQLite, and records the ingestion metadata.

---

## 2. Query Logs

Retrieve all stored logs

```powershell
python -m cli.main query
```

Retrieve the latest 10 logs

```powershell
python -m cli.main query --limit 10
```

Filter by severity

```powershell
python -m cli.main query --severity ERROR
```

Filter by HTTP status code

```powershell
python -m cli.main query --status-code 500
```

Filter by source IP

```powershell
python -m cli.main query --source-ip 192.168.1.100
```

Example using multiple filters

```powershell
python -m cli.main query --severity ERROR --status-code 500 --limit 10
```

---

## 3. View Detected Anomalies

Display all anomalies

```powershell
python -m cli.main anomalies
```

Show only critical anomalies

```powershell
python -m cli.main anomalies --severity CRITICAL
```

Limit displayed results

```powershell
python -m cli.main anomalies --limit 20
```

---

## 4. View System Statistics

```powershell
python -m cli.main stats
```

Statistics include:

* Total logs processed
* Severity distribution
* Top five error endpoints
* Top five source IP addresses

---

## 5. View Configured Alert Rules

```powershell
python -m cli.main rules
```

---

# REST API

Base URL

```
http://localhost:5000
```

The API returns JSON responses for all endpoints.

---

# Public Endpoints

## GET /logs

Returns parsed log entries.

Supported query parameters

| Parameter   | Description               |
| ----------- | ------------------------- |
| severity    | Filter by log severity    |
| source_ip   | Filter by IP address      |
| start_time  | Start timestamp           |
| end_time    | End timestamp             |
| format      | Log format                |
| status_code | HTTP status code          |
| limit       | Maximum number of records |

Example

```
GET /logs?severity=ERROR&status_code=500&limit=10
```

---

## GET /anomalies

Returns detected anomalies.

Optional filters

* severity
* start_time
* end_time
* limit

Example

```
GET /anomalies?severity=CRITICAL
```

---

## GET /ingestion/runs

Returns ingestion history including parsing statistics.

---

## POST /ingest

Triggers manual ingestion of a log file.

Request Body

```json
{
    "file_path":"sample_logs/app_sample.log"
}
```

Success Response

```json
{
    "status":"success",
    "message":"Successfully ingested sample_logs/app_sample.log"
}
```

---

# Protected Endpoints

The following endpoints require an API key.

Request Header

```
X-API-Key: change-me
```

---

## GET /stats/summary

Returns

* Total logs
* Severity breakdown
* Top five error endpoints
* Top five source IP addresses

---

## GET /rules

Returns all configured alert rules.

---

## POST /rules

Creates a new alert rule.

Example Request

```json
{
    "name":"HTTP 500 Spike",
    "description":"Detect excessive server errors",
    "condition_type":"status_code",
    "threshold":50,
    "window_mins":5,
    "severity":"HIGH",
    "cooldown_mins":5
}
```

---

## DELETE /rules/<id>

Deletes an existing alert rule.

Example

```
DELETE /rules/3
```

---

# Example Workflow

1. Start the Flask server.
2. Ingest one of the sample log files.
3. Query stored logs using the CLI.
4. View detected anomalies.
5. Retrieve statistics through either the CLI or REST API.
6. Create or remove alert rules as required.

The next section covers the project's implementation timeline, testing strategy, engineering decisions, and challenges encountered during development.


---

# Testing Strategy

The project includes both unit tests and integration tests.

## Unit Tests

Unit testing verifies individual components in isolation.

Covered modules include:

- Repository functions
- Database operations
- Parsing logic
- Ingestion tracking

SQLite in-memory databases were used wherever possible to ensure fast and isolated execution.

---

## Integration Tests

Integration tests validate the complete pipeline.

Typical workflow:

```
Generate Logs
        │
        ▼
Watchdog detects file
        │
        ▼
Parser Orchestrator
        │
        ▼
Validation
        │
        ▼
SQLite
        │
        ▼
Detection Engine
        │
        ▼
CLI / REST API
```

This ensures every subsystem functions correctly when combined.

---

# Software Engineering Principles

Several software engineering practices were intentionally followed throughout development.

## Modular Design

Each subsystem has a single responsibility.

Examples include:

- parser/
- detector/
- db/
- api/
- cli/

This keeps the codebase maintainable and extensible.

---

## Repository Pattern

Database access is isolated from business logic.

Benefits include:

- Cleaner architecture
- Easier testing
- Better maintainability
- Reduced SQL duplication

---

## Object-Oriented Design

Parser implementations inherit from a shared abstract base class.

Advantages:

- Code reuse
- Consistent interfaces
- Easier extension for future log formats

---

## Defensive Programming

The pipeline is designed to continue operating even when encountering malformed inputs.

Examples include:

- Invalid timestamps
- Missing fields
- Corrupted log entries
- Empty files
- Unicode decoding issues

Instead of crashing, problematic entries are skipped or recorded for inspection.

---

# Challenges Faced

## Supporting Multiple Log Formats

Apache, Nginx, and application logs all follow different structures.

A modular parser hierarchy combined with automatic format detection solved this problem while keeping the parsing engine extensible.

---

## Handling Malformed Logs

Real-world log files often contain incomplete records or unexpected formats.

Additional validation and normalization steps were introduced to prevent pipeline failures caused by malformed input.

---

## Database Concurrency

Simultaneous reads from the API and writes from the ingestion pipeline initially caused SQLite locking issues.

This was addressed by enabling SQLite's Write-Ahead Logging (WAL) mode, allowing concurrent read and write operations.

---

## Avoiding Duplicate Alerts

Without safeguards, the same anomaly could be reported repeatedly during consecutive detection windows.

Cooldown periods were added to each alert rule, preventing repeated alerts until the configured cooldown interval had elapsed.

---

## Building an Extensible Architecture

Rather than creating parser-specific code paths throughout the project, a shared parser abstraction and orchestrator were implemented.

As a result, adding support for new log formats now requires only implementing a new parser class.

---

---

# Project Highlights

This project demonstrates practical backend engineering concepts commonly used in production systems.

### Backend Development

* RESTful API development using Flask
* Command Line Interface using argparse
* Modular Python package structure
* Environment variable configuration
* API key authentication

---

### Database Engineering

* SQLite relational database
* Foreign key relationships
* Indexed queries
* Repository Pattern
* Ingestion metadata tracking
* Alert rule management

---

### Log Processing

* Multi-format log parsing
* Regex-based extraction
* Automatic parser selection
* Data validation and normalization
* Malformed log handling

---

### Anomaly Detection

* Sliding-window analysis
* Configurable alert rules
* Severity classification
* Cooldown mechanism
* Persistent anomaly tracking

---

### Software Engineering Practices

* Object-Oriented Design
* Repository Pattern
* Separation of Concerns
* Defensive Programming
* Automated Testing
* Modular Architecture

---

# Example Project Workflow

```
Generate or Receive Log File
              │
              ▼
      Watchdog detects file
              │
              ▼
     Parser Orchestrator
              │
              ▼
 Automatic Format Detection
              │
              ▼
       Regex Parser
              │
              ▼
 Validation & Normalization
              │
              ▼
      SQLite Database
              │
      ┌───────┴────────┐
      ▼                ▼
Sliding Window     REST API
 Detection            CLI
      │
      ▼
Anomaly Detection
```

---

# Performance Characteristics

The pipeline is designed to efficiently process structured log files while remaining lightweight enough to run locally.

Key characteristics include:

* Fast regex-based parsing
* Indexed database queries
* Lightweight SQLite backend
* Modular architecture for easy extension
* Low setup overhead with minimal dependencies

---

# Future Improvements

The current implementation establishes a strong foundation for a production-grade log analysis platform.

Potential future enhancements include:

## Infrastructure

* Docker containerization
* Docker Compose deployment
* PostgreSQL backend
* Redis caching
* Horizontal scaling

---

## Log Ingestion

* Kafka-based streaming
* RabbitMQ message queues
* Remote log collection
* Scheduled ingestion jobs
* Compressed log support

---

## Detection Engine

* Machine Learning anomaly detection
* Adaptive thresholds
* Behavioral analysis
* Time-series forecasting
* Custom detection plugins

---

## Monitoring

* Grafana dashboards
* Prometheus metrics
* Real-time monitoring dashboard
* Live alert visualization

---

## Security

* JWT Authentication
* OAuth2 integration
* Role-Based Access Control (RBAC)
* HTTPS deployment
* Audit logging

---

## Notifications

* Email alerts
* Slack notifications
* Microsoft Teams integration
* Discord webhooks
* SMS alerts

---

# Screenshots

The following screenshots can be added to showcase the project.

```
docs/screenshots/

├── architecture.png
├── cli_query.png
├── cli_stats.png
├── anomalies.png
├── api_logs_postman.png
├── api_stats_postman.png
└── database_schema.png
```

Example:

```markdown
## CLI Query

![CLI Query](docs/screenshots/cli_query.png)

## Statistics

![Statistics](docs/screenshots/cli_stats.png)

## REST API

![API](docs/screenshots/api_logs_postman.png)
```

Including screenshots significantly improves readability and gives recruiters a quick visual understanding of the project.

---

# Learning Outcomes

This project provided hands-on experience with:

* Backend system architecture
* REST API development
* Regular expression-based parsing
* SQLite database design
* Repository Pattern
* Object-Oriented Programming
* File system monitoring
* Anomaly detection algorithms
* Integration testing
* Technical documentation
* Software modularization
* Defensive programming techniques

---

# Acknowledgements

This project draws inspiration from modern log management and observability systems. It was built as a hands-on exploration of backend system design, log processing, anomaly detection, and REST API development using Python.

Open-source documentation and community resources for Python, Flask, SQLite, and related technologies were invaluable throughout the development process.

---

# Author

**Krishna Binu**

B.Tech – Electrical and Electronics Engineering

National Institute of Technology Tiruchirappalli (NIT Trichy)

---

# License

This project is released under the MIT License.

Feel free to use, modify, and extend it for learning, experimentation, or personal projects.
---

## Repository Status

**Version:** v1.0

**Status:** Completed

**Primary Technologies:** Python, Flask, SQLite, Watchdog

**Project Type:** Backend Systems • Log Processing • REST API • CLI • Anomaly Detection

