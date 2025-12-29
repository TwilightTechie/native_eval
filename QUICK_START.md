# Quick Start Guide - Bill Adjudication System

## 🚀 Get Started in 5 Minutes

This guide will help you quickly set up and test the bill adjudication system.

## What You'll Need

- Python 3.9+ or Docker
- PostgreSQL (or use Docker Compose)

## Option 1: Docker (Recommended)

The fastest way to get started:

```bash
# 1. Start all services
docker-compose up -d

# 2. Wait for services to be healthy (30 seconds)
docker-compose ps

# 3. Test the API
curl http://localhost:8000/

# 4. Open API documentation
# Visit: http://localhost:8000/docs
```

**That's it!** The system is now running with:
- PostgreSQL database with 5000 sample tariffs
- FastAPI server on port 8000
- Sample data pre-loaded

## Option 2: Local Python Setup

```bash
# 1. Install dependencies
pip install -r requirements.txt

# 2. Setup database (requires PostgreSQL installed)
createdb bill_adjudication
psql -d bill_adjudication -f database/schema.sql
psql -d bill_adjudication -f database/sample_data.sql

# 3. Set environment variable
export DATABASE_URL="postgresql://user:password@localhost:5432/bill_adjudication"

# 4. Start server
cd src
python api.py

# Server runs on: http://localhost:8000
```

## Test the System

### 1. Run Example Scripts

```bash
# Run all examples (no database needed)
python examples/usage_examples.py
```

This demonstrates:
- Simple 2-item bill adjudication
- Large 60-item bill processing
- Mixed scenarios (approved/adjusted/rejected)
- Performance with 5000 tariffs

### 2. Run Tests

```bash
# Run all tests
pytest tests/ -v

# Expected output:
# ✓ 15+ tests pass
# ✓ Processing time < 100ms for 60 items
```

### 3. Try the API

**Adjudicate a simple bill:**

```bash
curl -X POST http://localhost:8000/api/bills/adjudicate \
  -H "Content-Type: application/json" \
  -d '{
    "bill_number": "TEST-001",
    "bill_date": "2025-12-29",
    "customer_id": "CUST-TEST",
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
        "quantity": 1,
        "unit_price": 50.00,
        "total_amount": 50.00
      }
    ]
  }'
```

**Expected response:**
```json
{
  "bill_id": "TEST-001",
  "status": "completed",
  "summary": {
    "total_billed": 200.00,
    "total_approved": 200.00,
    "total_adjusted": 0.00,
    "total_rejected": 0.00,
    "items_approved": 2,
    "items_adjusted": 0,
    "items_rejected": 0
  },
  "processing_time_ms": 45.2
}
```

## Understanding the Results

Each bill adjudication returns:

- **Approved**: Billed amount matches tariff rate ✓
- **Adjusted**: Billed amount exceeds tariff (adjusted down) ⚠️
- **Rejected**: No matching tariff found ✗

## Key Features Demonstrated

✅ **Fast Processing**: 60 line items in < 100ms  
✅ **5000 Tariffs**: O(1) lookup via hash cache  
✅ **Rate Validation**: Automatic overcharge detection  
✅ **Date Validation**: Checks tariff effective dates  
✅ **Audit Trail**: Complete history of decisions  

## Next Steps

1. **Explore API**: Visit http://localhost:8000/docs for interactive API documentation
2. **Read System Design**: See `SYSTEM_DESIGN.md` for architecture details
3. **View Examples**: Check `examples/usage_examples.py` for code samples
4. **Run Tests**: Execute `pytest tests/ -v` to see all test scenarios

## Common Commands

```bash
# Stop Docker services
docker-compose down

# View logs
docker-compose logs -f api

# Run tests in Docker
docker-compose exec api pytest tests/ -v

# Search tariffs
curl "http://localhost:8000/api/tariffs/search?code=MED&limit=5"

# Get adjudication summary
curl "http://localhost:8000/api/reports/adjudication-summary"
```

## Performance Expectations

| Operation | Expected Time |
|-----------|---------------|
| Single line item | 1-2 ms |
| 60 line items | < 100 ms |
| Bill with DB save | < 150 ms |
| Tariff lookup | < 1 ms |

## Troubleshooting

**API not responding?**
```bash
# Check if services are running
docker-compose ps

# Restart services
docker-compose restart api
```

**Database connection error?**
```bash
# Check database is running
docker-compose ps postgres

# View database logs
docker-compose logs postgres
```

**Need help?**
- Check `IMPLEMENTATION_GUIDE.md` for detailed troubleshooting
- Review `SYSTEM_DESIGN.md` for architecture details
- See test files in `tests/` for working examples

## Project Structure

```
/workspace/
├── README.md              # Main documentation
├── QUICK_START.md         # This file
├── SYSTEM_DESIGN.md       # Detailed design
├── IMPLEMENTATION_GUIDE.md # Deployment guide
├── src/
│   ├── adjudication_engine.py  # Core logic
│   ├── database.py             # Database layer
│   └── api.py                  # REST API
├── database/
│   ├── schema.sql         # Database schema
│   └── sample_data.sql    # Sample tariffs
├── tests/
│   ├── test_adjudication_engine.py
│   └── test_integration.py
└── examples/
    └── usage_examples.py  # Runnable examples
```

## Success!

You now have a fully functional bill adjudication system that can:
- Process 60-item bills in under 100ms
- Match against 5000+ tariff records
- Automatically detect overcharges
- Maintain complete audit trails

**Next**: Try adjudicating your own bills via the API at http://localhost:8000/docs
