"""
Unit tests for Bill Adjudication Engine
"""

import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pytest
from datetime import date, timedelta
from decimal import Decimal

from adjudication_engine import (
    Tariff, BillLineItem, AdjudicationResult,
    TariffCache, AdjudicationEngine
)


@pytest.fixture
def sample_tariffs():
    """Create sample tariff data for testing"""
    today = date.today()
    yesterday = today - timedelta(days=1)
    tomorrow = today + timedelta(days=1)
    
    return [
        Tariff(
            id=1,
            code='MED-001',
            description='General Consultation',
            rate=Decimal('150.00'),
            unit_of_measure='visit',
            category='medical',
            effective_date=yesterday,
            expiry_date=None,
            max_quantity=10,
            max_amount=None,
            is_active=True
        ),
        Tariff(
            id=2,
            code='DIA-001',
            description='Blood Test',
            rate=Decimal('50.00'),
            unit_of_measure='test',
            category='diagnostic',
            effective_date=yesterday,
            expiry_date=None,
            max_quantity=None,
            max_amount=None,
            is_active=True
        ),
        Tariff(
            id=3,
            code='EXPIRED-001',
            description='Expired Service',
            rate=Decimal('100.00'),
            unit_of_measure='visit',
            category='medical',
            effective_date=yesterday - timedelta(days=365),
            expiry_date=yesterday - timedelta(days=1),
            max_quantity=None,
            max_amount=None,
            is_active=False
        ),
        Tariff(
            id=4,
            code='FUTURE-001',
            description='Future Service',
            rate=Decimal('200.00'),
            unit_of_measure='visit',
            category='medical',
            effective_date=tomorrow,
            expiry_date=None,
            max_quantity=None,
            max_amount=None,
            is_active=True
        )
    ]


@pytest.fixture
def tariff_cache(sample_tariffs):
    """Create tariff cache with sample data"""
    cache = TariffCache()
    cache.load_tariffs(sample_tariffs)
    return cache


@pytest.fixture
def adjudication_engine(tariff_cache):
    """Create adjudication engine"""
    return AdjudicationEngine(tariff_cache)


class TestTariffCache:
    """Tests for TariffCache"""
    
    def test_load_tariffs(self, sample_tariffs):
        """Test loading tariffs into cache"""
        cache = TariffCache()
        cache.load_tariffs(sample_tariffs)
        
        assert cache.load_count == len(sample_tariffs)
        assert len(cache.tariffs_by_code) > 0
        assert len(cache.tariffs_by_id) == len(sample_tariffs)
    
    def test_find_valid_tariff(self, tariff_cache):
        """Test finding a valid tariff"""
        today = date.today()
        tariff = tariff_cache.find_tariff('MED-001', today)
        
        assert tariff is not None
        assert tariff.code == 'MED-001'
        assert tariff.rate == Decimal('150.00')
    
    def test_find_nonexistent_tariff(self, tariff_cache):
        """Test finding a non-existent tariff"""
        today = date.today()
        tariff = tariff_cache.find_tariff('NONEXISTENT', today)
        
        assert tariff is None
    
    def test_find_expired_tariff(self, tariff_cache):
        """Test that expired tariffs are not returned"""
        today = date.today()
        tariff = tariff_cache.find_tariff('EXPIRED-001', today)
        
        assert tariff is None
    
    def test_find_future_tariff(self, tariff_cache):
        """Test that future tariffs are not returned for today"""
        today = date.today()
        tariff = tariff_cache.find_tariff('FUTURE-001', today)
        
        assert tariff is None
    
    def test_get_tariff_by_id(self, tariff_cache):
        """Test getting tariff by ID"""
        tariff = tariff_cache.get_tariff_by_id(1)
        
        assert tariff is not None
        assert tariff.id == 1
        assert tariff.code == 'MED-001'


class TestAdjudicationEngine:
    """Tests for AdjudicationEngine"""
    
    def test_adjudicate_approved_line_item(self, adjudication_engine):
        """Test adjudicating a line item that should be approved"""
        today = date.today()
        line_item = BillLineItem(
            line_number=1,
            service_code='MED-001',
            service_description='General Consultation',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('150.00'),
            billed_amount=Decimal('150.00')
        )
        
        result = adjudication_engine.adjudicate_line_item(
            line_item, today, 'CUST-001'
        )
        
        assert result.status == 'approved'
        assert result.approved_amount == Decimal('150.00')
        assert result.adjusted_amount == Decimal('0.00')
        assert result.matched_tariff_id == 1
        assert result.rejection_reason is None
    
    def test_adjudicate_adjusted_line_item(self, adjudication_engine):
        """Test adjudicating a line item with overcharge (should be adjusted)"""
        today = date.today()
        line_item = BillLineItem(
            line_number=1,
            service_code='MED-001',
            service_description='General Consultation',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('200.00'),
            billed_amount=Decimal('200.00')  # Over tariff rate
        )
        
        result = adjudication_engine.adjudicate_line_item(
            line_item, today, 'CUST-001'
        )
        
        assert result.status == 'adjusted'
        assert result.approved_amount == Decimal('150.00')
        assert result.adjusted_amount == Decimal('50.00')
        assert result.matched_tariff_id == 1
        assert result.rejection_reason is not None
    
    def test_adjudicate_rejected_line_item(self, adjudication_engine):
        """Test adjudicating a line item with no tariff match (should be rejected)"""
        today = date.today()
        line_item = BillLineItem(
            line_number=1,
            service_code='INVALID-CODE',
            service_description='Unknown Service',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('100.00'),
            billed_amount=Decimal('100.00')
        )
        
        result = adjudication_engine.adjudicate_line_item(
            line_item, today, 'CUST-001'
        )
        
        assert result.status == 'rejected'
        assert result.approved_amount == Decimal('0.00')
        assert result.matched_tariff_id is None
        assert result.rejection_reason == 'No matching tariff found'
    
    def test_adjudicate_quantity_calculation(self, adjudication_engine):
        """Test adjudication with quantity > 1"""
        today = date.today()
        line_item = BillLineItem(
            line_number=1,
            service_code='DIA-001',
            service_description='Blood Test',
            service_date=today,
            quantity=Decimal('3'),
            unit_price=Decimal('50.00'),
            billed_amount=Decimal('150.00')
        )
        
        result = adjudication_engine.adjudicate_line_item(
            line_item, today, 'CUST-001'
        )
        
        assert result.status == 'approved'
        assert result.approved_amount == Decimal('150.00')  # 50 * 3
    
    def test_adjudicate_full_bill(self, adjudication_engine):
        """Test adjudicating a complete bill"""
        today = date.today()
        line_items = [
            BillLineItem(
                line_number=1,
                service_code='MED-001',
                service_description='Consultation',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('150.00'),
                billed_amount=Decimal('150.00')
            ),
            BillLineItem(
                line_number=2,
                service_code='DIA-001',
                service_description='Blood Test',
                service_date=today,
                quantity=Decimal('2'),
                unit_price=Decimal('50.00'),
                billed_amount=Decimal('100.00')
            ),
            BillLineItem(
                line_number=3,
                service_code='INVALID',
                service_description='Unknown',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('75.00'),
                billed_amount=Decimal('75.00')
            )
        ]
        
        summary = adjudication_engine.adjudicate_bill(
            bill_id='BILL-001',
            bill_date=today,
            customer_id='CUST-001',
            line_items=line_items
        )
        
        assert summary.total_billed == Decimal('325.00')
        assert summary.total_approved == Decimal('250.00')
        assert summary.items_approved == 2
        assert summary.items_rejected == 1
        assert len(summary.line_items) == 3


class TestBusinessRulesEngine:
    """Tests for business rules"""
    
    def test_duplicate_detection(self):
        """Test duplicate line item detection"""
        from adjudication_engine import BusinessRulesEngine
        
        today = date.today()
        rules_engine = BusinessRulesEngine()
        
        line_items = [
            BillLineItem(
                line_number=1,
                service_code='MED-001',
                service_description='Consultation',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('150.00'),
                billed_amount=Decimal('150.00')
            ),
            BillLineItem(
                line_number=2,
                service_code='MED-001',  # Duplicate
                service_description='Consultation',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('150.00'),
                billed_amount=Decimal('150.00')
            )
        ]
        
        # Check second item is duplicate
        is_duplicate = rules_engine.check_duplicate(line_items, line_items[1])
        assert is_duplicate is True
        
        # Check first item is not duplicate
        is_duplicate = rules_engine.check_duplicate(line_items, line_items[0])
        assert is_duplicate is False


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
