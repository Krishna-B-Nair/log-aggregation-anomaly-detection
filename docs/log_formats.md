# Supported Log Formats

## 1. Apache Combined Log Format

**Format String:** `%h %l %u %t "%r" %>s %b "%{Referer}i" "%{User-agent}i"`

**Example:**
`192.168.1.50 - admin [15/Jun/2026:15:30:45 +0530] "GET /api/v1/users HTTP/1.1" 200 1024 "-" "Mozilla/5.0"`

**Target Regex:**

```regex
^(?P<ip>\S+) \S+ (?P<user>\S+) \[(?P<timestamp>[^\]]+)\] "(?P<method>[A-Z]+) (?P<path>\S+) (?P<protocol>[^"]+)" (?P<status>\d{3}) (?P<bytes>\d+|-) "(?P<referer>[^"]*)" "(?P<user_agent>[^"]*)"$ 
```

## 2. Nginx Access Log (Customized with timings)

**Format String:**
`$remote_addr - $remote_user [$time_local] "$request" $status $body_bytes_sent "$http_referer" "$http_user_agent" rt=$request_time uct=$upstream_connect_time`

**Example:**
`10.0.0.5 - - [15/Jun/2026:15:35:10 +0530] "POST /checkout HTTP/2.0" 500 512 "https://shop.local" "curl/7.81.0" rt=0.450 uct=0.012`

**Target Regex:**

```regex
^(?P<ip>\S+) \S+ (?P<user>\S+) \[(?P<timestamp>[^\]]+)\] "(?P<method>[A-Z]+) (?P<path>\S+) (?P<protocol>[^"]+)" (?P<status>\d{3}) (?P<bytes>\d+|-) "(?P<referer>[^"]*)" "(?P<user_agent>[^"]*)" rt=(?P<request_time>[\d.]+) uct=(?P<upstream_time>[\d.]+)$
```

## 3. Custom Application Log

**Format String:**
`YYYY-MM-DD HH:MM:SS,mmm [LEVEL] [Thread] Module - Message`

**Example:**
`2026-06-15 15:40:00,123 [ERROR] [Worker-1] db.connection - Connection timeout after 30000ms`

`2026-06-15 15:40:05,456 [CRITICAL] [MainThread] core.parser - Traceback (most recent call last): ...`

**Target Regex:**

```regex
^(?P<timestamp>\d{4}-\d{2}-\d{2} \d{2}:\d{2}:\d{2},\d{3}) \[(?P<level>(DEBUG|INFO|WARN|ERROR|CRITICAL))\] \[(?P<thread>[^\]]+)\] (?P<module>\S+) - (?P<message>(?:.|\n(?!\d{4}-\d{2}-\d{2}))*)$
```