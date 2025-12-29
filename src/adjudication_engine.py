"""
Bill Adjudication Engine - Core Module

This module implements the core adjudication logic for processing bills
against a tariff database.
"""

from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class Tariff:
    """Represents a tariff entry from the database"""
    id: int
    code: str
    description: str
    rate: Decimal
    unit_of_measure: str
    category: str
    effective_date: date
    expiry_date: Optional[date]
    max_quantity: Optional[int]
    max_amount: Optional[Decimal]
    is_active: bool


@dataclass
class BillLineItem:
    """Represents a single line item in a bill"""
    line_number: int
    service_code: str
    service_description: str
    service_date: date
    quantity: Decimal
    unit_price: Decimal
    billed_amount: Decimal
    modifier_codes: Optional[str] = None


@dataclass
class AdjudicationResult:
    """Result of adjudicating a single line item"""
    line_number: int
    service_code: str
    billed_amount: Decimal
    approved_amount: Decimal
    adjusted_amount: Decimal
    status: str  # 'approved', 'adjusted', 'rejected'
    matched_tariff_id: Optional[int]
    rejection_reason: Optional[str]
    rules_applied: List[str]


@dataclass
class BillAdjudicationSummary:
    """Summary of entire bill adjudication"""
    bill_id: str
    total_billed: Decimal
    total_approved: Decimal
    total_adjusted: Decimal
    total_rejected: Decimal
    items_approved: int
    items_adjusted: int
    items_rejected: int
    line_items: List[AdjudicationResult]
    processing_time_ms: float


class TariffCache:
    """In-memory cache for tariff lookups with O(1) access"""
    
    def __init__(self):
        self.tariffs_by_code: Dict[str, List[Tariff]] = {}
        self.tariffs_by_id: Dict[int, Tariff] = {}
        self.load_count = 0
        
    def load_tariffs(self, tariffs: List[Tariff]) -> None:
        """Load tariffs into memory and build indexes"""
        logger.info(f"Loading {len(tariffs)} tariffs into cache...")
        
        for tariff in tariffs:
            # Index by ID for fast lookup
            self.tariffs_by_id[tariff.id] = tariff
            
            # Index by code (can have multiple tariffs per code with different dates)
            if tariff.code not in self.tariffs_by_code:
                self.tariffs_by_code[tariff.code] = []
            self.tariffs_by_code[tariff.code].append(tariff)
        
        # Sort tariffs by effective_date for each code (newest first)
        for code in self.tariffs_by_code:
            self.tariffs_by_code[code].sort(
                key=lambda t: t.effective_date, 
                reverse=True
            )
        
        self.load_count = len(tariffs)
        logger.info(f"Cache loaded successfully with {self.load_count} tariffs")
    
    def find_tariff(self, service_code: str, service_date: date) -> Optional[Tariff]:
        """
        Find matching tariff for a service code on a specific date
        
        Returns the most recent active tariff that is valid on service_date
        """
        if service_code not in self.tariffs_by_code:
            return None
        
        # Get all tariffs for this code (already sorted by effective_date desc)
        candidates = self.tariffs_by_code[service_code]
        
        for tariff in candidates:
            # Check if tariff is active
            if not tariff.is_active:
                continue
            
            # Check if service_date is within tariff validity period
            if service_date < tariff.effective_date:
                continue
            
            if tariff.expiry_date and service_date > tariff.expiry_date:
                continue
            
            # Found valid tariff
            return tariff
        
        return None
    
    def get_tariff_by_id(self, tariff_id: int) -> Optional[Tariff]:
        """Get tariff by ID"""
        return self.tariffs_by_id.get(tariff_id)


class AdjudicationEngine:
    """Core engine for bill adjudication"""
    
    def __init__(self, tariff_cache: TariffCache):
        self.tariff_cache = tariff_cache
        self.rules_engine = BusinessRulesEngine()
    
    def adjudicate_line_item(
        self, 
        line_item: BillLineItem,
        bill_date: date,
        customer_id: str
    ) -> AdjudicationResult:
        """
        Adjudicate a single bill line item
        
        Process:
        1. Find matching tariff
        2. Validate date range
        3. Validate rate
        4. Apply business rules
        5. Return result
        """
        rules_applied = []
        
        # Step 1: Find matching tariff
        tariff = self.tariff_cache.find_tariff(
            line_item.service_code, 
            line_item.service_date
        )
        
        if not tariff:
            return AdjudicationResult(
                line_number=line_item.line_number,
                service_code=line_item.service_code,
                billed_amount=line_item.billed_amount,
                approved_amount=Decimal('0.00'),
                adjusted_amount=Decimal('0.00'),
                status='rejected',
                matched_tariff_id=None,
                rejection_reason='No matching tariff found',
                rules_applied=['no_tariff_match']
            )
        
        # Step 2: Validate rate
        expected_amount = tariff.rate * line_item.quantity
        
        # Step 3: Apply business rules
        if line_item.billed_amount <= expected_amount:
            # Billed amount is within tariff rate - APPROVED
            return AdjudicationResult(
                line_number=line_item.line_number,
                service_code=line_item.service_code,
                billed_amount=line_item.billed_amount,
                approved_amount=line_item.billed_amount,
                adjusted_amount=Decimal('0.00'),
                status='approved',
                matched_tariff_id=tariff.id,
                rejection_reason=None,
                rules_applied=['rate_check_passed']
            )
        else:
            # Billed amount exceeds tariff rate - ADJUSTED
            adjusted_diff = line_item.billed_amount - expected_amount
            return AdjudicationResult(
                line_number=line_item.line_number,
                service_code=line_item.service_code,
                billed_amount=line_item.billed_amount,
                approved_amount=expected_amount,
                adjusted_amount=adjusted_diff,
                status='adjusted',
                matched_tariff_id=tariff.id,
                rejection_reason=f'Billed amount ${line_item.billed_amount} exceeds tariff rate ${expected_amount}',
                rules_applied=['rate_adjustment']
            )
    
    def adjudicate_bill(
        self,
        bill_id: str,
        bill_date: date,
        customer_id: str,
        line_items: List[BillLineItem]
    ) -> BillAdjudicationSummary:
        """
        Adjudicate entire bill with all line items
        
        Returns summary with results for each line item
        """
        start_time = datetime.now()
        
        logger.info(f"Starting adjudication for bill {bill_id} with {len(line_items)} line items")
        
        results = []
        total_billed = Decimal('0.00')
        total_approved = Decimal('0.00')
        total_adjusted = Decimal('0.00')
        total_rejected = Decimal('0.00')
        
        items_approved = 0
        items_adjusted = 0
        items_rejected = 0
        
        # Process each line item
        for line_item in line_items:
            result = self.adjudicate_line_item(line_item, bill_date, customer_id)
            results.append(result)
            
            total_billed += line_item.billed_amount
            
            if result.status == 'approved':
                total_approved += result.approved_amount
                items_approved += 1
            elif result.status == 'adjusted':
                total_approved += result.approved_amount
                total_adjusted += result.adjusted_amount
                items_adjusted += 1
            elif result.status == 'rejected':
                total_rejected += line_item.billed_amount
                items_rejected += 1
        
        # Calculate processing time
        end_time = datetime.now()
        processing_time_ms = (end_time - start_time).total_seconds() * 1000
        
        logger.info(f"Adjudication completed in {processing_time_ms:.2f}ms")
        logger.info(f"Results: {items_approved} approved, {items_adjusted} adjusted, {items_rejected} rejected")
        
        return BillAdjudicationSummary(
            bill_id=bill_id,
            total_billed=total_billed,
            total_approved=total_approved,
            total_adjusted=total_adjusted,
            total_rejected=total_rejected,
            items_approved=items_approved,
            items_adjusted=items_adjusted,
            items_rejected=items_rejected,
            line_items=results,
            processing_time_ms=processing_time_ms
        )


class BusinessRulesEngine:
    """Engine for applying business rules during adjudication"""
    
    def __init__(self):
        self.rules = []
    
    def check_duplicate(
        self, 
        line_items: List[BillLineItem], 
        current_item: BillLineItem
    ) -> bool:
        """Check if line item is a duplicate"""
        duplicates = [
            item for item in line_items
            if item.service_code == current_item.service_code
            and item.service_date == current_item.service_date
            and item.line_number < current_item.line_number
        ]
        return len(duplicates) > 0
    
    def check_frequency_limit(
        self,
        service_code: str,
        customer_id: str,
        service_date: date,
        max_per_period: int
    ) -> bool:
        """Check if service exceeds frequency limits"""
        # This would query database for historical usage
        # Placeholder implementation
        return True
    
    def check_bundling_rules(
        self,
        line_items: List[BillLineItem]
    ) -> List[str]:
        """Check if any bundling rules apply"""
        # Check if services should be bundled
        # Placeholder implementation
        return []


# Utility functions for data conversion
def decimal_to_float(value: Decimal) -> float:
    """Convert Decimal to float for JSON serialization"""
    return float(value)


def date_to_string(value: date) -> str:
    """Convert date to ISO format string"""
    return value.isoformat()
