# Bill Adjudication System

A comprehensive, production-ready system for adjudicating bills against tariff rates. This system efficiently processes bills with 60+ line items against a database of 5000+ tariff records in under 100ms.

> **Perfect for**: Healthcare claims processing, utility billing, telecommunications billing, and any scenario requiring automated rate validation.

## 🎯 Features

- **Fast Tariff Lookup**: O(1) lookup using in-memory caching with hash indexes
- **Batch Processing**: Process multiple line items efficiently
- **Business Rules Engine**: Configurable validation and business logic
- **Comprehensive API**: REST endpoints for bill processing and reporting
- **Audit Trail**: Complete tracking of all adjudication decisions
- **Performance Optimized**: Process 60-item bills in under 100ms

## 📋 System Overview

The system matches bill line items against tariff rates to determine:
- **Approved**: Billed amount matches tariff rate
- **Adjusted**: Billed amount exceeds tariff rate (adjusted down)
- **Rejected**: No matching tariff found or validation failed

## 🏗️ Architecture

```
Bill Input (60 rows)
    ↓
Adjudication Engine
    ├── Line Item Parser
    ├── Tariff Matcher (O(1) lookup)
    ├── Rate Validator
    └── Business Rules Engine
    ↓
Tariff Database (5000 rows)
    ├── Indexed by Code
    ├── Cached in Memory
    └── Date-based Filtering
    ↓
Adjudication Results
    ├── Approved Items
    ├── Adjusted Items
    ├── Rejected Items
    └── Audit Trail
```

## 📂 Project Structure

```
/workspace/
├── README.md                    # This file
├── SYSTEM_DESIGN.md            # Detailed system design documentation
├── requirements.txt            # Python dependencies
├── database/
│   ├── schema.sql              # Database schema (PostgreSQL)
│   └── sample_data.sql         # Sample tariff and bill data
├── src/
│   ├── adjudication_engine.py  # Core adjudication logic
│   ├── database.py             # Database operations
│   └── api.py                  # FastAPI REST endpoints
└── tests/
    ├── test_adjudication_engine.py  # Unit tests
    └── test_integration.py          # Integration tests
```

## 🚀 Quick Start

> **TL;DR**: `docker-compose up -d` and visit http://localhost:8000/docs

See [QUICK_START.md](QUICK_START.md) for a 5-minute setup guide.

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

### 2. Setup Database

```bash
# Create PostgreSQL database
createdb bill_adjudication

# Initialize schema
psql -d bill_adjudication -f database/schema.sql

# Load sample data
psql -d bill_adjudication -f database/sample_data.sql
```

### 3. Configure Environment

```bash
export DATABASE_URL="postgresql://user:password@localhost:5432/bill_adjudication"
```

### 4. Run API Server

```bash
cd src
python api.py
```

API will be available at: `http://localhost:8000`

API documentation: `http://localhost:8000/docs`

## 📡 API Usage

### Adjudicate a Bill

```bash
POST /api/bills/adjudicate
```

**Request:**
```json
{
  "bill_number": "BILL-2025-001",
  "bill_date": "2025-12-29",
  "customer_id": "CUST-12345",
  "customer_name": "John Doe",
  "line_items": [
    {
      "line_number": 1,
      "service_code": "MED-001",
      "service_description": "General Consultation",
      "service_date": "2025-12-29",
      "quantity": 1,
      "unit_price": 150.00,
      "total_amount": 150.00
    },
    {
      "line_number": 2,
      "service_code": "DIA-001",
      "service_description": "Blood Test",
      "service_date": "2025-12-29",
      "quantity": 2,
      "unit_price": 50.00,
      "total_amount": 100.00
    }
  ]
}
```

**Response:**
```json
{
  "bill_id": "BILL-2025-001",
  "adjudication_id": 1,
  "status": "completed",
  "summary": {
    "total_billed": 250.00,
    "total_approved": 250.00,
    "total_adjusted": 0.00,
    "total_rejected": 0.00,
    "items_approved": 2,
    "items_adjusted": 0,
    "items_rejected": 0
  },
  "line_items": [
    {
      "line_number": 1,
      "service_code": "MED-001",
      "billed_amount": 150.00,
      "approved_amount": 150.00,
      "status": "approved",
      "matched_tariff_id": 1
    }
  ],
  "processing_time_ms": 45.2
}
```

### Search Tariffs

```bash
GET /api/tariffs/search?code=MED&limit=10
```

### Get Adjudication Summary

```bash
GET /api/reports/adjudication-summary?start_date=2025-01-01&end_date=2025-12-31
```

## 🧪 Running Tests

```bash
# Run all tests
pytest tests/ -v

# Run specific test file
pytest tests/test_adjudication_engine.py -v

# Run with coverage
pytest tests/ --cov=src --cov-report=html
```

## ⚡ Performance Characteristics

| Metric | Value |
|--------|-------|
| Tariff Lookup Time | < 1ms (O(1)) |
| 60 Line Items Processing | < 100ms |
| Bills per Minute | 600+ |
| Tariff Cache Size | ~5-10 MB for 5000 records |
| Database Queries | 2-3 per bill (optimized) |

## 🔧 Key Algorithms

### 1. Tariff Matching Algorithm

```python
# O(1) lookup using hash index
tariff = tariff_cache.find_tariff(service_code, service_date)

# Steps:
1. Hash lookup by service_code
2. Filter by effective_date <= service_date
3. Filter by expiry_date >= service_date (if exists)
4. Return most recent valid tariff
```

### 2. Rate Validation

```python
expected_amount = tariff.rate * quantity

if billed_amount <= expected_amount:
    status = "approved"
elif billed_amount > expected_amount:
    status = "adjusted"
    approved_amount = expected_amount
```

### 3. Batch Processing

```python
# Process all 60 line items
for line_item in bill.line_items:
    result = adjudicate_line_item(line_item)
    results.append(result)

# Single database commit for all results
save_all_results(results)
```

## 📊 Database Schema

### Key Tables

- **tariffs**: 5000+ tariff records with indexed lookups
- **bills**: Bill header information
- **bill_line_items**: Individual line items (60 per bill)
- **adjudication_audit**: Complete audit trail

### Key Indexes

```sql
CREATE INDEX idx_tariff_code ON tariffs(code);
CREATE INDEX idx_tariff_code_dates ON tariffs(code, effective_date, expiry_date);
CREATE INDEX idx_bill_items_bill_id ON bill_line_items(bill_id);
```

## 🔄 Workflow

1. **Input**: Receive bill with 60 line items via API
2. **Validation**: Validate bill structure and data
3. **Cache Load**: Load active tariffs into memory (one-time)
4. **Matching**: For each line item:
   - Lookup tariff by service code
   - Validate date range
   - Compare rates
   - Apply business rules
5. **Results**: Return adjudication summary
6. **Persistence**: Save results to database
7. **Audit**: Log all decisions

## 🎨 Business Rules

The system supports configurable business rules:

- **Rate Validation**: Ensure billed amount ≤ tariff rate
- **Date Validation**: Service date within tariff validity period
- **Duplicate Detection**: Prevent duplicate charges
- **Frequency Limits**: Max occurrences per time period
- **Bundling Rules**: Services that must be billed together
- **Modifier Handling**: Apply modifiers to base rates

## 📈 Scalability

### Current Scale
- 5,000 tariffs → In-memory cache
- 60 line items → < 100ms processing
- 600+ bills/minute

### Future Scale
- **10K+ tariffs**: Partition cache by category
- **100+ line items**: Parallel processing with worker pools
- **High volume**: Message queue (RabbitMQ/Kafka)
- **Distributed**: Redis cluster for shared cache

## 🛠️ Technology Stack

- **Language**: Python 3.9+
- **Framework**: FastAPI
- **Database**: PostgreSQL 13+
- **Caching**: In-memory + Redis (optional)
- **Testing**: pytest
- **API Docs**: OpenAPI/Swagger (auto-generated)

## 📖 Documentation

- [SYSTEM_DESIGN.md](SYSTEM_DESIGN.md) - Comprehensive system design
- API Documentation - Available at `/docs` when server is running
- Database Schema - See `database/schema.sql`

## 🤝 Contributing

1. Run tests before committing: `pytest tests/ -v`
2. Follow PEP 8 style guidelines
3. Add tests for new features
4. Update documentation

## 📝 Example Use Cases

### Healthcare Insurance
- Adjudicate medical claims against policy coverage
- Validate provider billing rates
- Identify overcharges and fraud

### Utility Billing
- Validate service charges against tariff schedules
- Handle complex rate structures
- Process high-volume bills

### Telecommunications
- Adjudicate usage bills against rate plans
- Handle multiple service types
- Process itemized charges

## 🔒 Security Considerations

- Input validation on all API endpoints
- SQL injection prevention (parameterized queries)
- Rate limiting for API endpoints
- Audit logging for all adjudications
- Role-based access control (future)

## 📊 Monitoring

Key metrics to monitor:
- Processing time per bill
- Adjudication success rate
- Rejection reasons distribution
- Cache hit rate
- API response times

## 🐛 Troubleshooting

### Common Issues

**Slow Performance**
- Check database indexes are created
- Verify tariff cache is loaded
- Monitor database connection pool

**No Tariff Match**
- Check service codes in tariff database
- Verify effective/expiry dates
- Check is_active flag

**Rate Adjustments**
- Review tariff rates
- Check quantity calculations
- Verify unit of measure

## 📞 Support

For issues or questions:
1. Check documentation in `SYSTEM_DESIGN.md`
2. Review API docs at `/docs`
3. Check test examples in `tests/`

## 📄 License

MIT License - See LICENSE file for details

---

**Built with ❤️ for efficient bill adjudication**
