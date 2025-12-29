# Bill Adjudication System Design

## Overview
A bill adjudication system validates and processes bills by matching line items against tariff rates from a database. This system handles 5000 tariff records and bills with ~60 line items each.

## System Architecture

### 1. Components

```
┌─────────────────┐
│   Bill Input    │
│   (60 rows)     │
└────────┬────────┘
         │
         ▼
┌─────────────────────────────────────┐
│   Adjudication Engine               │
│   - Line Item Parser                │
│   - Tariff Matcher                  │
│   - Rate Validator                  │
│   - Business Rules Engine           │
└────────┬────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│   Tariff Database                   │
│   (5000 rows)                       │
│   - Code Index                      │
│   - Rate Cache                      │
└─────────────────────────────────────┘
         │
         ▼
┌─────────────────────────────────────┐
│   Adjudication Results              │
│   - Approved Items                  │
│   - Rejected Items                  │
│   - Adjusted Amounts                │
│   - Audit Trail                     │
└─────────────────────────────────────┘
```

### 2. Key Features

- **Fast Tariff Lookup**: Indexed search across 5000 tariff records
- **Batch Processing**: Process all 60 bill line items efficiently
- **Rule Engine**: Apply business rules and validation logic
- **Audit Trail**: Track all adjudication decisions
- **Error Handling**: Manage unmatched codes and edge cases

## Data Model

### Tariff Table
```sql
tariffs:
  - id (primary key)
  - code (indexed) - service/product code
  - description
  - rate/amount
  - unit_of_measure
  - effective_date
  - expiry_date
  - category
  - modifier_codes (optional)
```

### Bill Table
```sql
bills:
  - id (primary key)
  - bill_number
  - bill_date
  - customer_id
  - status (pending/adjudicated/rejected)
  - total_amount
  - adjudicated_amount
  - created_at
```

### Bill Line Items Table
```sql
bill_line_items:
  - id (primary key)
  - bill_id (foreign key)
  - line_number
  - service_code
  - description
  - quantity
  - unit_price
  - total_amount
  - adjudication_status
  - matched_tariff_id
  - approved_amount
  - rejection_reason
```

## Adjudication Algorithm

### Step 1: Pre-processing
```python
1. Load tariff data into memory/cache (with indexes)
2. Parse bill and extract line items
3. Validate bill structure and data integrity
```

### Step 2: Line Item Matching
```python
For each bill line item:
  1. Extract service code
  2. Look up tariff in database (O(1) with index)
  3. Check date validity (effective_date <= bill_date < expiry_date)
  4. Match modifiers if applicable
```

### Step 3: Rate Validation
```python
For each matched tariff:
  1. Compare billed amount vs tariff rate
  2. Validate quantity and unit of measure
  3. Apply business rules:
     - Max allowed amount
     - Bundling rules
     - Frequency limits
  4. Calculate approved amount
```

### Step 4: Decision Making
```python
For each line item:
  IF match found AND rate valid:
    - Status = APPROVED
    - Approved amount = min(billed, tariff_rate * quantity)
  ELIF match found BUT rate invalid:
    - Status = ADJUSTED
    - Approved amount = tariff_rate * quantity
    - Flag = "Rate adjusted"
  ELSE:
    - Status = REJECTED
    - Approved amount = 0
    - Reason = "No tariff match" or specific error
```

## Performance Optimization

### 1. Database Indexes
```sql
CREATE INDEX idx_tariff_code ON tariffs(code);
CREATE INDEX idx_tariff_code_date ON tariffs(code, effective_date, expiry_date);
CREATE INDEX idx_bill_items_bill_id ON bill_line_items(bill_id);
```

### 2. Caching Strategy
- **In-Memory Cache**: Load frequently used tariffs (hot data)
- **Redis Cache**: Store tariff lookups with TTL
- **Query Optimization**: Use batch queries for multiple lookups

### 3. Parallel Processing
- Process multiple bill line items concurrently
- Use connection pooling for database access
- Batch database updates

### 4. Algorithm Complexity
- Single tariff lookup: O(1) with hash index
- Processing 60 line items: O(60) = O(n)
- Total time: < 1 second for typical bill

## API Design

### POST /api/bills/adjudicate
```json
Request:
{
  "bill_id": "B123456",
  "bill_date": "2025-12-29",
  "line_items": [
    {
      "line_number": 1,
      "service_code": "SVC001",
      "quantity": 2,
      "unit_price": 100.00,
      "total_amount": 200.00
    }
  ]
}

Response:
{
  "bill_id": "B123456",
  "adjudication_id": "ADJ789",
  "status": "completed",
  "summary": {
    "total_billed": 6000.00,
    "total_approved": 5500.00,
    "total_adjusted": 500.00,
    "total_rejected": 0.00,
    "items_approved": 55,
    "items_adjusted": 4,
    "items_rejected": 1
  },
  "line_items": [
    {
      "line_number": 1,
      "service_code": "SVC001",
      "billed_amount": 200.00,
      "approved_amount": 200.00,
      "status": "approved",
      "matched_tariff_id": 123
    }
  ]
}
```

## Business Rules Engine

### Common Rules
1. **Rate Validation**: Billed amount cannot exceed tariff rate
2. **Date Validation**: Service date must fall within tariff effective period
3. **Duplicate Detection**: Prevent duplicate charges for same service
4. **Bundling**: Some services are bundled and cannot be billed separately
5. **Frequency Limits**: Maximum occurrences per time period
6. **Co-pay Rules**: Apply patient responsibility amounts

## Error Handling

### Error Types
1. **No Tariff Match**: Service code not found in tariff database
2. **Expired Tariff**: Service date outside tariff validity period
3. **Rate Exceeded**: Billed amount > allowed tariff rate
4. **Invalid Quantity**: Quantity doesn't match unit of measure
5. **Business Rule Violation**: Failed specific validation rules

### Error Recovery
- Log all errors with context
- Assign to manual review queue if needed
- Provide clear rejection reasons
- Support reprocessing after corrections

## Scalability Considerations

### Current Scale
- 5000 tariffs → fits in memory (~5-10 MB)
- 60 line items per bill → processes in < 1 second
- Can handle 100+ bills per minute

### Future Scale
- **10K+ tariffs**: Partition by category, use distributed cache
- **100+ line items**: Parallel processing, async jobs
- **High volume**: Message queue (RabbitMQ/Kafka), worker pools

## Technology Stack Recommendations

### Backend
- **Language**: Python (with pandas for data processing) or Java/Go for high performance
- **Framework**: FastAPI or Django REST Framework
- **Database**: PostgreSQL (excellent indexing, JSONB support)
- **Cache**: Redis for hot tariff data

### Processing
- **Async Tasks**: Celery for background processing
- **Job Queue**: RabbitMQ or AWS SQS
- **Batch Processing**: Apache Spark for large volumes

## Monitoring & Audit

### Metrics to Track
1. Processing time per bill
2. Adjudication success rate
3. Rejection reasons distribution
4. Average approved vs billed amounts
5. Tariff lookup performance

### Audit Requirements
1. Log all adjudication decisions
2. Store original and adjudicated data
3. Track who/when/why for manual overrides
4. Maintain version history of tariffs

## Implementation Phases

### Phase 1: Core Engine (Week 1-2)
- Database schema
- Basic adjudication logic
- Tariff matching algorithm

### Phase 2: Business Rules (Week 3)
- Rules engine implementation
- Validation logic
- Error handling

### Phase 3: API & Integration (Week 4)
- REST API endpoints
- Input validation
- Response formatting

### Phase 4: Optimization (Week 5)
- Caching implementation
- Parallel processing
- Performance tuning

### Phase 5: Monitoring (Week 6)
- Logging and metrics
- Dashboard
- Alerting
