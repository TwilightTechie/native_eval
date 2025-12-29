"""
Database operations for bill adjudication system
"""

import psycopg2
from psycopg2.extras import RealDictCursor
from typing import List, Optional, Dict, Any
from datetime import date, datetime
from decimal import Decimal
import logging

from adjudication_engine import Tariff, BillLineItem, AdjudicationResult

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class DatabaseConnection:
    """Manages database connections and operations"""
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
        self.conn = None
    
    def connect(self):
        """Establish database connection"""
        try:
            self.conn = psycopg2.connect(self.connection_string)
            logger.info("Database connection established")
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            raise
    
    def disconnect(self):
        """Close database connection"""
        if self.conn:
            self.conn.close()
            logger.info("Database connection closed")
    
    def __enter__(self):
        self.connect()
        return self
    
    def __exit__(self, exc_type, exc_val, exc_tb):
        if exc_type:
            self.conn.rollback()
        else:
            self.conn.commit()
        self.disconnect()


class TariffRepository:
    """Repository for tariff data access"""
    
    def __init__(self, db_conn: DatabaseConnection):
        self.db = db_conn
    
    def load_all_active_tariffs(self) -> List[Tariff]:
        """Load all active tariffs from database"""
        query = """
            SELECT 
                id, code, description, rate, unit_of_measure, 
                category, effective_date, expiry_date, 
                max_quantity, max_amount, is_active
            FROM tariffs
            WHERE is_active = true
            ORDER BY code, effective_date DESC
        """
        
        with self.db.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query)
            rows = cursor.fetchall()
            
            tariffs = []
            for row in rows:
                tariffs.append(Tariff(
                    id=row['id'],
                    code=row['code'],
                    description=row['description'],
                    rate=row['rate'],
                    unit_of_measure=row['unit_of_measure'],
                    category=row['category'],
                    effective_date=row['effective_date'],
                    expiry_date=row['expiry_date'],
                    max_quantity=row['max_quantity'],
                    max_amount=row['max_amount'],
                    is_active=row['is_active']
                ))
            
            logger.info(f"Loaded {len(tariffs)} active tariffs")
            return tariffs
    
    def find_tariff_by_code(self, code: str, service_date: date) -> Optional[Tariff]:
        """Find tariff by code for a specific date"""
        query = """
            SELECT 
                id, code, description, rate, unit_of_measure, 
                category, effective_date, expiry_date, 
                max_quantity, max_amount, is_active
            FROM tariffs
            WHERE code = %s
                AND is_active = true
                AND effective_date <= %s
                AND (expiry_date IS NULL OR expiry_date >= %s)
            ORDER BY effective_date DESC
            LIMIT 1
        """
        
        with self.db.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, (code, service_date, service_date))
            row = cursor.fetchone()
            
            if not row:
                return None
            
            return Tariff(
                id=row['id'],
                code=row['code'],
                description=row['description'],
                rate=row['rate'],
                unit_of_measure=row['unit_of_measure'],
                category=row['category'],
                effective_date=row['effective_date'],
                expiry_date=row['expiry_date'],
                max_quantity=row['max_quantity'],
                max_amount=row['max_amount'],
                is_active=row['is_active']
            )


class BillRepository:
    """Repository for bill data access"""
    
    def __init__(self, db_conn: DatabaseConnection):
        self.db = db_conn
    
    def get_bill(self, bill_id: int) -> Optional[Dict[str, Any]]:
        """Get bill by ID"""
        query = """
            SELECT 
                id, bill_number, bill_date, customer_id, customer_name,
                total_billed_amount, status
            FROM bills
            WHERE id = %s
        """
        
        with self.db.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, (bill_id,))
            return cursor.fetchone()
    
    def get_bill_line_items(self, bill_id: int) -> List[BillLineItem]:
        """Get all line items for a bill"""
        query = """
            SELECT 
                line_number, service_code, service_description,
                service_date, quantity, unit_price, billed_amount,
                modifier_codes
            FROM bill_line_items
            WHERE bill_id = %s
            ORDER BY line_number
        """
        
        with self.db.conn.cursor(cursor_factory=RealDictCursor) as cursor:
            cursor.execute(query, (bill_id,))
            rows = cursor.fetchall()
            
            line_items = []
            for row in rows:
                line_items.append(BillLineItem(
                    line_number=row['line_number'],
                    service_code=row['service_code'],
                    service_description=row['service_description'],
                    service_date=row['service_date'],
                    quantity=row['quantity'],
                    unit_price=row['unit_price'],
                    billed_amount=row['billed_amount'],
                    modifier_codes=row['modifier_codes']
                ))
            
            return line_items
    
    def save_adjudication_results(
        self, 
        bill_id: int, 
        results: List[AdjudicationResult]
    ) -> None:
        """Save adjudication results to database"""
        update_query = """
            UPDATE bill_line_items
            SET 
                adjudication_status = %s,
                matched_tariff_id = %s,
                approved_amount = %s,
                adjusted_amount = %s,
                rejection_reason = %s,
                updated_at = CURRENT_TIMESTAMP
            WHERE bill_id = %s AND line_number = %s
        """
        
        with self.db.conn.cursor() as cursor:
            for result in results:
                cursor.execute(update_query, (
                    result.status,
                    result.matched_tariff_id,
                    result.approved_amount,
                    result.adjusted_amount,
                    result.rejection_reason,
                    bill_id,
                    result.line_number
                ))
            
            self.db.conn.commit()
            logger.info(f"Saved adjudication results for {len(results)} line items")
    
    def update_bill_status(
        self, 
        bill_id: int, 
        status: str,
        total_approved: Decimal,
        total_adjusted: Decimal,
        total_rejected: Decimal
    ) -> None:
        """Update bill status after adjudication"""
        query = """
            UPDATE bills
            SET 
                status = %s,
                total_approved_amount = %s,
                total_adjusted_amount = %s,
                total_rejected_amount = %s,
                adjudication_date = CURRENT_TIMESTAMP,
                updated_at = CURRENT_TIMESTAMP
            WHERE id = %s
        """
        
        with self.db.conn.cursor() as cursor:
            cursor.execute(query, (
                status,
                total_approved,
                total_adjusted,
                total_rejected,
                bill_id
            ))
            self.db.conn.commit()
            logger.info(f"Updated bill {bill_id} status to {status}")
    
    def create_audit_trail(
        self,
        bill_id: int,
        line_item_id: Optional[int],
        action: str,
        original_amount: Decimal,
        final_amount: Decimal,
        tariff_id: Optional[int],
        rule_applied: str,
        reason: Optional[str]
    ) -> None:
        """Create audit trail entry"""
        query = """
            INSERT INTO adjudication_audit 
            (bill_id, line_item_id, action, original_amount, final_amount,
             tariff_id, rule_applied, reason, performed_by)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
        """
        
        with self.db.conn.cursor() as cursor:
            cursor.execute(query, (
                bill_id,
                line_item_id,
                action,
                original_amount,
                final_amount,
                tariff_id,
                rule_applied,
                reason,
                'system'
            ))
            self.db.conn.commit()


class AdjudicationService:
    """High-level service for bill adjudication"""
    
    def __init__(self, connection_string: str):
        self.connection_string = connection_string
    
    def adjudicate_bill(self, bill_id: int) -> Dict[str, Any]:
        """
        Main method to adjudicate a bill
        
        Steps:
        1. Load bill and line items from database
        2. Load tariffs into cache
        3. Run adjudication engine
        4. Save results back to database
        5. Return summary
        """
        with DatabaseConnection(self.connection_string) as db:
            # Load repositories
            tariff_repo = TariffRepository(db)
            bill_repo = BillRepository(db)
            
            # Get bill details
            bill = bill_repo.get_bill(bill_id)
            if not bill:
                raise ValueError(f"Bill {bill_id} not found")
            
            # Get line items
            line_items = bill_repo.get_bill_line_items(bill_id)
            logger.info(f"Processing bill {bill['bill_number']} with {len(line_items)} line items")
            
            # Load tariffs
            from adjudication_engine import TariffCache, AdjudicationEngine
            
            tariff_cache = TariffCache()
            tariffs = tariff_repo.load_all_active_tariffs()
            tariff_cache.load_tariffs(tariffs)
            
            # Run adjudication
            engine = AdjudicationEngine(tariff_cache)
            summary = engine.adjudicate_bill(
                bill_id=bill['bill_number'],
                bill_date=bill['bill_date'],
                customer_id=bill['customer_id'],
                line_items=line_items
            )
            
            # Save results
            bill_repo.save_adjudication_results(bill_id, summary.line_items)
            
            # Update bill status
            bill_repo.update_bill_status(
                bill_id=bill_id,
                status='adjudicated',
                total_approved=summary.total_approved,
                total_adjusted=summary.total_adjusted,
                total_rejected=summary.total_rejected
            )
            
            # Create audit trail
            for result in summary.line_items:
                bill_repo.create_audit_trail(
                    bill_id=bill_id,
                    line_item_id=None,  # Would need to query for actual ID
                    action=result.status,
                    original_amount=result.billed_amount,
                    final_amount=result.approved_amount,
                    tariff_id=result.matched_tariff_id,
                    rule_applied=','.join(result.rules_applied),
                    reason=result.rejection_reason
                )
            
            return {
                'bill_id': bill['bill_number'],
                'status': 'completed',
                'summary': {
                    'total_billed': float(summary.total_billed),
                    'total_approved': float(summary.total_approved),
                    'total_adjusted': float(summary.total_adjusted),
                    'total_rejected': float(summary.total_rejected),
                    'items_approved': summary.items_approved,
                    'items_adjusted': summary.items_adjusted,
                    'items_rejected': summary.items_rejected,
                    'processing_time_ms': summary.processing_time_ms
                }
            }
