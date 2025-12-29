"""
FastAPI REST API for Bill Adjudication System
"""

from fastapi import FastAPI, HTTPException, BackgroundTasks, Depends
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from typing import List, Optional
from datetime import date
from decimal import Decimal
import logging
import os

from database import AdjudicationService
from adjudication_engine import BillLineItem

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Initialize FastAPI app
app = FastAPI(
    title="Bill Adjudication API",
    description="API for processing and adjudicating medical bills against tariff rates",
    version="1.0.0"
)

# CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Database configuration
DATABASE_URL = os.getenv(
    "DATABASE_URL", 
    "postgresql://user:password@localhost:5432/bill_adjudication"
)


# ============================================
# Request/Response Models
# ============================================

class LineItemRequest(BaseModel):
    """Request model for a bill line item"""
    line_number: int = Field(..., description="Sequential line number")
    service_code: str = Field(..., description="Service/procedure code")
    service_description: str = Field(..., description="Description of service")
    service_date: date = Field(..., description="Date service was performed")
    quantity: float = Field(..., gt=0, description="Quantity of service")
    unit_price: float = Field(..., gt=0, description="Unit price")
    total_amount: float = Field(..., gt=0, description="Total amount")
    modifier_codes: Optional[str] = Field(None, description="Modifier codes")


class BillAdjudicationRequest(BaseModel):
    """Request model for bill adjudication"""
    bill_number: str = Field(..., description="Unique bill identifier")
    bill_date: date = Field(..., description="Bill date")
    customer_id: str = Field(..., description="Customer/patient ID")
    customer_name: Optional[str] = Field(None, description="Customer name")
    line_items: List[LineItemRequest] = Field(..., min_items=1, description="Bill line items")


class LineItemResult(BaseModel):
    """Response model for adjudicated line item"""
    line_number: int
    service_code: str
    billed_amount: float
    approved_amount: float
    adjusted_amount: float
    status: str  # approved, adjusted, rejected
    matched_tariff_id: Optional[int]
    rejection_reason: Optional[str]
    rules_applied: List[str]


class AdjudicationSummary(BaseModel):
    """Summary of adjudication results"""
    total_billed: float
    total_approved: float
    total_adjusted: float
    total_rejected: float
    items_approved: int
    items_adjusted: int
    items_rejected: int


class BillAdjudicationResponse(BaseModel):
    """Response model for bill adjudication"""
    bill_id: str
    adjudication_id: Optional[int]
    status: str
    summary: AdjudicationSummary
    line_items: List[LineItemResult]
    processing_time_ms: float


class TariffInfo(BaseModel):
    """Tariff information response"""
    id: int
    code: str
    description: str
    rate: float
    unit_of_measure: str
    category: str
    effective_date: date
    expiry_date: Optional[date]


class HealthCheckResponse(BaseModel):
    """Health check response"""
    status: str
    version: str
    database: str


# ============================================
# API Endpoints
# ============================================

@app.get("/", response_model=HealthCheckResponse)
async def health_check():
    """Health check endpoint"""
    return HealthCheckResponse(
        status="healthy",
        version="1.0.0",
        database="connected"
    )


@app.post("/api/bills/adjudicate", response_model=BillAdjudicationResponse)
async def adjudicate_bill(request: BillAdjudicationRequest):
    """
    Adjudicate a bill with multiple line items
    
    This endpoint:
    1. Receives a bill with line items
    2. Matches each line item against tariff database
    3. Validates rates and applies business rules
    4. Returns adjudication results
    """
    try:
        logger.info(f"Received adjudication request for bill {request.bill_number}")
        logger.info(f"Processing {len(request.line_items)} line items")
        
        # Initialize service
        service = AdjudicationService(DATABASE_URL)
        
        # Store bill in database first
        from database import DatabaseConnection, BillRepository
        
        with DatabaseConnection(DATABASE_URL) as db:
            bill_repo = BillRepository(db)
            
            # Create bill record
            with db.conn.cursor() as cursor:
                cursor.execute("""
                    INSERT INTO bills 
                    (bill_number, bill_date, customer_id, customer_name, 
                     total_billed_amount, status)
                    VALUES (%s, %s, %s, %s, %s, %s)
                    RETURNING id
                """, (
                    request.bill_number,
                    request.bill_date,
                    request.customer_id,
                    request.customer_name or '',
                    sum(item.total_amount for item in request.line_items),
                    'pending'
                ))
                bill_id = cursor.fetchone()[0]
                db.conn.commit()
            
            # Create line items
            with db.conn.cursor() as cursor:
                for item in request.line_items:
                    cursor.execute("""
                        INSERT INTO bill_line_items
                        (bill_id, line_number, service_code, service_description,
                         service_date, quantity, unit_price, billed_amount,
                         modifier_codes, adjudication_status)
                        VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s, %s)
                    """, (
                        bill_id,
                        item.line_number,
                        item.service_code,
                        item.service_description,
                        item.service_date,
                        Decimal(str(item.quantity)),
                        Decimal(str(item.unit_price)),
                        Decimal(str(item.total_amount)),
                        item.modifier_codes,
                        'pending'
                    ))
                db.conn.commit()
        
        # Run adjudication
        result = service.adjudicate_bill(bill_id)
        
        # Convert to response format
        from database import DatabaseConnection, BillRepository
        
        with DatabaseConnection(DATABASE_URL) as db:
            bill_repo = BillRepository(db)
            line_items_results = bill_repo.get_bill_line_items(bill_id)
            
            # Get adjudication results
            with db.conn.cursor() as cursor:
                cursor.execute("""
                    SELECT 
                        line_number, service_code, billed_amount,
                        approved_amount, adjusted_amount, adjudication_status,
                        matched_tariff_id, rejection_reason
                    FROM bill_line_items
                    WHERE bill_id = %s
                    ORDER BY line_number
                """, (bill_id,))
                rows = cursor.fetchall()
                
                line_items = []
                for row in rows:
                    line_items.append(LineItemResult(
                        line_number=row[0],
                        service_code=row[1],
                        billed_amount=float(row[2]),
                        approved_amount=float(row[3] or 0),
                        adjusted_amount=float(row[4] or 0),
                        status=row[5],
                        matched_tariff_id=row[6],
                        rejection_reason=row[7],
                        rules_applied=[]
                    ))
        
        return BillAdjudicationResponse(
            bill_id=request.bill_number,
            adjudication_id=bill_id,
            status="completed",
            summary=AdjudicationSummary(**result['summary']),
            line_items=line_items,
            processing_time_ms=result['summary']['processing_time_ms']
        )
        
    except Exception as e:
        logger.error(f"Error adjudicating bill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/bills/{bill_id}", response_model=dict)
async def get_bill(bill_id: int):
    """Get bill details and adjudication results"""
    try:
        from database import DatabaseConnection, BillRepository
        
        with DatabaseConnection(DATABASE_URL) as db:
            bill_repo = BillRepository(db)
            bill = bill_repo.get_bill(bill_id)
            
            if not bill:
                raise HTTPException(status_code=404, detail="Bill not found")
            
            line_items = bill_repo.get_bill_line_items(bill_id)
            
            return {
                "bill": dict(bill),
                "line_items": [vars(item) for item in line_items]
            }
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error retrieving bill: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/tariffs/search", response_model=List[TariffInfo])
async def search_tariffs(
    code: Optional[str] = None,
    category: Optional[str] = None,
    limit: int = 100
):
    """Search tariffs by code or category"""
    try:
        from database import DatabaseConnection
        
        with DatabaseConnection(DATABASE_URL) as db:
            with db.conn.cursor() as cursor:
                query = """
                    SELECT id, code, description, rate, unit_of_measure,
                           category, effective_date, expiry_date
                    FROM tariffs
                    WHERE is_active = true
                """
                params = []
                
                if code:
                    query += " AND code ILIKE %s"
                    params.append(f"%{code}%")
                
                if category:
                    query += " AND category = %s"
                    params.append(category)
                
                query += " LIMIT %s"
                params.append(limit)
                
                cursor.execute(query, params)
                rows = cursor.fetchall()
                
                results = []
                for row in rows:
                    results.append(TariffInfo(
                        id=row[0],
                        code=row[1],
                        description=row[2],
                        rate=float(row[3]),
                        unit_of_measure=row[4],
                        category=row[5],
                        effective_date=row[6],
                        expiry_date=row[7]
                    ))
                
                return results
    except Exception as e:
        logger.error(f"Error searching tariffs: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reports/unmatched-codes")
async def get_unmatched_codes():
    """Get report of service codes that couldn't be matched to tariffs"""
    try:
        from database import DatabaseConnection
        
        with DatabaseConnection(DATABASE_URL) as db:
            with db.conn.cursor() as cursor:
                cursor.execute("""
                    SELECT * FROM v_unmatched_service_codes
                    LIMIT 100
                """)
                rows = cursor.fetchall()
                
                results = []
                for row in rows:
                    results.append({
                        "service_code": row[0],
                        "description": row[1],
                        "occurrence_count": row[2],
                        "total_billed_amount": float(row[3]),
                        "first_seen": row[4].isoformat(),
                        "last_seen": row[5].isoformat()
                    })
                
                return results
    except Exception as e:
        logger.error(f"Error fetching unmatched codes: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/reports/adjudication-summary")
async def get_adjudication_summary(
    start_date: Optional[date] = None,
    end_date: Optional[date] = None
):
    """Get summary statistics for adjudications"""
    try:
        from database import DatabaseConnection
        
        with DatabaseConnection(DATABASE_URL) as db:
            with db.conn.cursor() as cursor:
                query = """
                    SELECT 
                        COUNT(*) as total_bills,
                        SUM(total_billed_amount) as total_billed,
                        SUM(total_approved_amount) as total_approved,
                        SUM(total_adjusted_amount) as total_adjusted,
                        SUM(total_rejected_amount) as total_rejected
                    FROM bills
                    WHERE status = 'adjudicated'
                """
                params = []
                
                if start_date:
                    query += " AND bill_date >= %s"
                    params.append(start_date)
                
                if end_date:
                    query += " AND bill_date <= %s"
                    params.append(end_date)
                
                cursor.execute(query, params)
                row = cursor.fetchone()
                
                return {
                    "total_bills": row[0],
                    "total_billed": float(row[1] or 0),
                    "total_approved": float(row[2] or 0),
                    "total_adjusted": float(row[3] or 0),
                    "total_rejected": float(row[4] or 0)
                }
    except Exception as e:
        logger.error(f"Error fetching summary: {e}")
        raise HTTPException(status_code=500, detail=str(e))


# ============================================
# Startup/Shutdown Events
# ============================================

@app.on_event("startup")
async def startup_event():
    """Initialize resources on startup"""
    logger.info("Bill Adjudication API starting up...")
    logger.info(f"Database URL: {DATABASE_URL}")


@app.on_event("shutdown")
async def shutdown_event():
    """Cleanup resources on shutdown"""
    logger.info("Bill Adjudication API shutting down...")


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
