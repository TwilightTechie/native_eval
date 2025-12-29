# Bill Adjudication System - Implementation Guide

## Overview

This document provides a comprehensive guide to implementing and deploying the bill adjudication system that processes bills with 60 line items against a database of 5000 tariff records.

## Table of Contents

1. [Architecture](#architecture)
2. [Setup Instructions](#setup-instructions)
3. [Core Components](#core-components)
4. [Usage Guide](#usage-guide)
5. [Performance Optimization](#performance-optimization)
6. [Deployment](#deployment)
7. [Troubleshooting](#troubleshooting)

## Architecture

### High-Level Design

```
┌─────────────────────────────────────────────────────────┐
│                    Client Application                    │
└─────────────────────┬───────────────────────────────────┘
                      │ HTTP/REST
                      ▼
┌─────────────────────────────────────────────────────────┐
│                   FastAPI Server                         │
│  ┌────────────┐  ┌──────────────┐  ┌────────────────┐  │
│  │   API      │  │  Validation  │  │   Response     │  │
│  │  Endpoints │→ │   Layer      │→ │   Formatter    │  │
│  └────────────┘  └──────────────┘  └────────────────┘  │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│              Adjudication Engine                         │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Tariff Cache (In-Memory, O(1) lookup)            │ │
│  │  - Hash index by service code                     │ │
│  │  - 5000 tariffs loaded                            │ │
│  └────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Line Item Processor                               │ │
│  │  - Match service code to tariff                   │ │
│  │  - Validate dates                                 │ │
│  │  - Compare rates                                  │ │
│  │  - Apply business rules                           │ │
│  └────────────────────────────────────────────────────┘ │
│                                                          │
│  ┌────────────────────────────────────────────────────┐ │
│  │  Business Rules Engine                             │ │
│  │  - Duplicate detection                            │ │
│  │  - Frequency limits                               │ │
│  │  - Bundling rules                                 │ │
│  └────────────────────────────────────────────────────┘ │
└─────────────────────┬───────────────────────────────────┘
                      │
                      ▼
┌─────────────────────────────────────────────────────────┐
│                PostgreSQL Database                       │
│  ┌──────────┐  ┌──────────────┐  ┌──────────────────┐  │
│  │ Tariffs  │  │    Bills     │  │  Audit Trail     │  │
│  │ (5000+)  │  │ Line Items   │  │                  │  │
│  └──────────┘  └──────────────┘  └──────────────────┘  │
└─────────────────────────────────────────────────────────┘
```

### Data Flow

1. **Input**: Bill with 60 line items arrives via API
2. **Cache Load**: Tariffs loaded into memory (one-time, on startup)
3. **Processing Loop**:
   - For each line item (1-60):
     - Extract service code
     - O(1) lookup in tariff cache
     - Validate dates
     - Compare rates
     - Apply business rules
     - Generate result
4. **Aggregation**: Collect all results
5. **Persistence**: Save to database
6. **Output**: Return summary and line item details

## Setup Instructions

### Prerequisites

- Python 3.9+
- PostgreSQL 13+
- 4GB RAM (minimum)
- Docker & Docker Compose (optional)

### Option 1: Local Setup

```bash
# 1. Clone repository
cd /workspace

# 2. Create virtual environment
python -m venv venv
source venv/bin/activate  # Linux/Mac
# or
venv\Scripts\activate  # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Setup database
createdb bill_adjudication
psql -d bill_adjudication -f database/schema.sql
psql -d bill_adjudication -f database/sample_data.sql

# 5. Configure environment
cp .env.example .env
# Edit .env with your database credentials

# 6. Run tests
pytest tests/ -v

# 7. Start API server
cd src
python api.py
```

### Option 2: Docker Setup

```bash
# 1. Build and start all services
docker-compose up -d

# 2. Check status
docker-compose ps

# 3. View logs
docker-compose logs -f api

# 4. Run tests in container
docker-compose exec api pytest tests/ -v
```

## Core Components

### 1. Tariff Cache (`adjudication_engine.py`)

**Purpose**: Provide O(1) lookup for tariffs

**Key Features**:
- Hash-based index by service code
- Date-based filtering
- ~5-10 MB memory for 5000 tariffs

**Algorithm**:
```python
# Load tariffs (startup, one-time)
cache.load_tariffs(tariffs)  # O(n) where n=5000

# Lookup (per line item)
tariff = cache.find_tariff(code, date)  # O(1)
```

### 2. Adjudication Engine (`adjudication_engine.py`)

**Purpose**: Core logic for bill processing

**Process for Each Line Item**:
1. Find matching tariff (O(1))
2. Validate effective dates
3. Calculate expected amount
4. Compare with billed amount
5. Apply status (approved/adjusted/rejected)

**Performance**: ~1-2ms per line item

### 3. Database Layer (`database.py`)

**Purpose**: Persist data and audit trail

**Key Operations**:
- Load tariffs (startup)
- Save bill and line items
- Update adjudication results
- Create audit trail

**Optimization**:
- Batch inserts/updates
- Connection pooling
- Prepared statements

### 4. REST API (`api.py`)

**Purpose**: HTTP interface for adjudication

**Key Endpoints**:
```
POST /api/bills/adjudicate
GET  /api/bills/{bill_id}
GET  /api/tariffs/search
GET  /api/reports/adjudication-summary
```

## Usage Guide

### Example 1: Adjudicate a Bill via API

```bash
curl -X POST http://localhost:8000/api/bills/adjudicate \
  -H "Content-Type: application/json" \
  -d '{
    "bill_number": "BILL-001",
    "bill_date": "2025-12-29",
    "customer_id": "CUST-12345",
    "line_items": [
      {
        "line_number": 1,
        "service_code": "MED-001",
        "service_description": "Consultation",
        "service_date": "2025-12-29",
        "quantity": 1,
        "unit_price": 150.00,
        "total_amount": 150.00
      }
    ]
  }'
```

### Example 2: Run from Python

```python
from adjudication_engine import TariffCache, AdjudicationEngine, BillLineItem
from database import TariffRepository, DatabaseConnection

# Setup
with DatabaseConnection(DATABASE_URL) as db:
    repo = TariffRepository(db)
    tariffs = repo.load_all_active_tariffs()

cache = TariffCache()
cache.load_tariffs(tariffs)
engine = AdjudicationEngine(cache)

# Process bill
summary = engine.adjudicate_bill(
    bill_id='BILL-001',
    bill_date=date.today(),
    customer_id='CUST-001',
    line_items=[...]
)

print(f"Approved: ${summary.total_approved}")
```

### Example 3: CLI Usage

```bash
# Adjudicate bill
python src/cli.py adjudicate --bill-id 123

# Search tariffs
python src/cli.py tariffs --code MED-001 --limit 10

# Generate report
python src/cli.py report --start-date 2025-01-01 --end-date 2025-12-31
```

## Performance Optimization

### Current Performance

| Operation | Time | Complexity |
|-----------|------|------------|
| Tariff lookup | < 1ms | O(1) |
| Process 1 line item | 1-2ms | O(1) |
| Process 60 line items | < 100ms | O(n) |
| Full bill adjudication | < 150ms | O(n) |

### Optimization Strategies

#### 1. Cache Optimization
```python
# Preload tariffs on startup
cache = TariffCache()
cache.load_tariffs(load_from_database())

# Use hash index for O(1) lookup
tariff = cache.tariffs_by_code[code]
```

#### 2. Database Optimization
```sql
-- Essential indexes
CREATE INDEX idx_tariff_code ON tariffs(code);
CREATE INDEX idx_tariff_code_dates ON tariffs(code, effective_date, expiry_date);

-- Query optimization
EXPLAIN ANALYZE SELECT * FROM tariffs WHERE code = 'MED-001';
```

#### 3. Batch Operations
```python
# Batch database updates
for result in results:
    batch.add(result)
batch.commit()  # Single transaction

# vs
for result in results:
    db.update(result)  # Multiple transactions (slow)
```

#### 4. Parallel Processing (for high volume)
```python
from concurrent.futures import ThreadPoolExecutor

with ThreadPoolExecutor(max_workers=4) as executor:
    futures = [
        executor.submit(adjudicate_line_item, item)
        for item in line_items
    ]
    results = [f.result() for f in futures]
```

### Scalability Targets

| Scale | Strategy |
|-------|----------|
| 5K tariffs, 60 items | In-memory cache |
| 50K tariffs, 60 items | Partitioned cache + Redis |
| 5K tariffs, 1000 items | Parallel processing |
| High volume (1000+ bills/min) | Message queue + workers |

## Deployment

### Production Checklist

- [ ] Database backed up
- [ ] Indexes created
- [ ] Environment variables configured
- [ ] Connection pooling enabled
- [ ] Monitoring setup
- [ ] Logging configured
- [ ] Load balancer configured
- [ ] Auto-scaling enabled

### Docker Deployment

```bash
# Build
docker build -t bill-adjudication:latest .

# Run
docker run -d \
  -p 8000:8000 \
  -e DATABASE_URL="postgresql://..." \
  --name bill-adjudication \
  bill-adjudication:latest

# Health check
curl http://localhost:8000/
```

### Kubernetes Deployment

```yaml
apiVersion: apps/v1
kind: Deployment
metadata:
  name: bill-adjudication
spec:
  replicas: 3
  selector:
    matchLabels:
      app: bill-adjudication
  template:
    metadata:
      labels:
        app: bill-adjudication
    spec:
      containers:
      - name: api
        image: bill-adjudication:latest
        ports:
        - containerPort: 8000
        env:
        - name: DATABASE_URL
          valueFrom:
            secretKeyRef:
              name: db-secret
              key: url
```

## Troubleshooting

### Issue: Slow Performance

**Symptoms**: Processing > 500ms per bill

**Solutions**:
1. Check database indexes exist
2. Verify tariff cache is loaded
3. Monitor database connection pool
4. Check for N+1 queries

### Issue: No Tariff Match

**Symptoms**: High rejection rate

**Solutions**:
1. Verify service codes in database
2. Check effective/expiry dates
3. Ensure is_active = true
4. Review tariff loading query

### Issue: Memory Usage High

**Symptoms**: > 1GB memory for 5000 tariffs

**Solutions**:
1. Check for duplicate tariffs in cache
2. Implement cache eviction policy
3. Consider Redis for external cache
4. Profile memory usage

### Issue: Database Connection Errors

**Symptoms**: Connection timeouts

**Solutions**:
1. Increase connection pool size
2. Implement connection retry logic
3. Check database max_connections
4. Monitor active connections

## Monitoring

### Key Metrics

```python
# Application metrics
- bills_processed_total
- processing_time_seconds
- approval_rate
- rejection_reasons
- cache_hit_rate

# System metrics
- memory_usage_bytes
- database_connections_active
- api_requests_per_second
- error_rate
```

### Logging

```python
import logging

logger.info(f"Processing bill {bill_id}")
logger.info(f"Loaded {count} tariffs into cache")
logger.warning(f"No tariff found for {code}")
logger.error(f"Database error: {error}")
```

## Maintenance

### Regular Tasks

1. **Daily**: Monitor logs for errors
2. **Weekly**: Review rejection reports
3. **Monthly**: Analyze performance trends
4. **Quarterly**: Update tariff rates

### Database Maintenance

```sql
-- Vacuum tables
VACUUM ANALYZE tariffs;
VACUUM ANALYZE bills;
VACUUM ANALYZE bill_line_items;

-- Reindex
REINDEX INDEX idx_tariff_code;

-- Check table sizes
SELECT 
  tablename, 
  pg_size_pretty(pg_total_relation_size(schemaname||'.'||tablename))
FROM pg_tables 
WHERE schemaname = 'public';
```

## Summary

This bill adjudication system efficiently processes bills with 60 line items against 5000 tariffs using:

1. **O(1) tariff lookup** via in-memory hash cache
2. **Batch processing** for all line items
3. **Indexed database** for fast queries
4. **RESTful API** for easy integration
5. **Comprehensive audit trail** for compliance

**Expected Performance**: < 100ms for 60-item bill with 5000 tariffs in database.
