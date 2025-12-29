"""
Integration tests for the complete bill adjudication workflow
"""

import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

import pytest
from datetime import date
from decimal import Decimal

# Mock database for testing
class MockDatabase:
    """Mock database for testing without real database connection"""
    
    def __init__(self):
        self.bills = {}
        self.line_items = {}
        self.tariffs = self._create_sample_tariffs()
    
    def _create_sample_tariffs(self):
        """Create sample tariff data"""
        from adjudication_engine import Tariff
        
        return [
            Tariff(
                id=1, code='MED-001', description='Consultation',
                rate=Decimal('150.00'), unit_of_measure='visit',
                category='medical', effective_date=date(2025, 1, 1),
                expiry_date=None, max_quantity=None, max_amount=None,
                is_active=True
            ),
            Tariff(
                id=2, code='DIA-001', description='Blood Test',
                rate=Decimal('50.00'), unit_of_measure='test',
                category='diagnostic', effective_date=date(2025, 1, 1),
                expiry_date=None, max_quantity=None, max_amount=None,
                is_active=True
            ),
            Tariff(
                id=3, code='PHR-001', description='Medication',
                rate=Decimal('5.00'), unit_of_measure='tablet',
                category='pharmacy', effective_date=date(2025, 1, 1),
                expiry_date=None, max_quantity=None, max_amount=None,
                is_active=True
            )
        ]


@pytest.fixture
def mock_db():
    """Fixture for mock database"""
    return MockDatabase()


class TestEndToEndWorkflow:
    """End-to-end tests for bill adjudication workflow"""
    
    def test_simple_bill_workflow(self, mock_db):
        """Test complete workflow for a simple bill"""
        from adjudication_engine import (
            TariffCache, AdjudicationEngine, BillLineItem
        )
        
        # Setup
        cache = TariffCache()
        cache.load_tariffs(mock_db.tariffs)
        engine = AdjudicationEngine(cache)
        
        # Create bill with line items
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
                quantity=Decimal('1'),
                unit_price=Decimal('50.00'),
                billed_amount=Decimal('50.00')
            )
        ]
        
        # Adjudicate
        summary = engine.adjudicate_bill(
            bill_id='BILL-001',
            bill_date=today,
            customer_id='CUST-001',
            line_items=line_items
        )
        
        # Verify results
        assert summary.total_billed == Decimal('200.00')
        assert summary.total_approved == Decimal('200.00')
        assert summary.items_approved == 2
        assert summary.items_rejected == 0
    
    def test_complex_bill_with_60_items(self, mock_db):
        """Test bill with 60 line items"""
        from adjudication_engine import (
            TariffCache, AdjudicationEngine, BillLineItem
        )
        
        # Setup
        cache = TariffCache()
        cache.load_tariffs(mock_db.tariffs)
        engine = AdjudicationEngine(cache)
        
        # Create bill with 60 line items
        today = date.today()
        line_items = []
        
        # 30 consultations
        for i in range(30):
            line_items.append(BillLineItem(
                line_number=i+1,
                service_code='MED-001',
                service_description=f'Consultation {i+1}',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('150.00'),
                billed_amount=Decimal('150.00')
            ))
        
        # 20 tests
        for i in range(20):
            line_items.append(BillLineItem(
                line_number=i+31,
                service_code='DIA-001',
                service_description=f'Blood Test {i+1}',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('50.00'),
                billed_amount=Decimal('50.00')
            ))
        
        # 10 medications
        for i in range(10):
            line_items.append(BillLineItem(
                line_number=i+51,
                service_code='PHR-001',
                service_description=f'Medication {i+1}',
                service_date=today,
                quantity=Decimal('20'),
                unit_price=Decimal('5.00'),
                billed_amount=Decimal('100.00')
            ))
        
        # Adjudicate
        summary = engine.adjudicate_bill(
            bill_id='BILL-002',
            bill_date=today,
            customer_id='CUST-002',
            line_items=line_items
        )
        
        # Verify results
        assert len(summary.line_items) == 60
        assert summary.items_approved == 60
        
        # Expected: 30*150 + 20*50 + 10*100 = 4500 + 1000 + 1000 = 6500
        assert summary.total_approved == Decimal('6500.00')
    
    def test_bill_with_adjustments_and_rejections(self, mock_db):
        """Test bill with various scenarios"""
        from adjudication_engine import (
            TariffCache, AdjudicationEngine, BillLineItem
        )
        
        # Setup
        cache = TariffCache()
        cache.load_tariffs(mock_db.tariffs)
        engine = AdjudicationEngine(cache)
        
        # Create bill with different scenarios
        today = date.today()
        line_items = [
            # Approved
            BillLineItem(
                line_number=1,
                service_code='MED-001',
                service_description='Consultation',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('150.00'),
                billed_amount=Decimal('150.00')
            ),
            # Adjusted (overcharged)
            BillLineItem(
                line_number=2,
                service_code='DIA-001',
                service_description='Blood Test',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('75.00'),  # Should be 50
                billed_amount=Decimal('75.00')
            ),
            # Rejected (no tariff)
            BillLineItem(
                line_number=3,
                service_code='INVALID-001',
                service_description='Unknown Service',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('100.00'),
                billed_amount=Decimal('100.00')
            )
        ]
        
        # Adjudicate
        summary = engine.adjudicate_bill(
            bill_id='BILL-003',
            bill_date=today,
            customer_id='CUST-003',
            line_items=line_items
        )
        
        # Verify results
        assert summary.items_approved == 1
        assert summary.items_adjusted == 1
        assert summary.items_rejected == 1
        
        # Total billed: 150 + 75 + 100 = 325
        assert summary.total_billed == Decimal('325.00')
        
        # Total approved: 150 + 50 + 0 = 200
        assert summary.total_approved == Decimal('200.00')
        
        # Total adjusted: 25
        assert summary.total_adjusted == Decimal('25.00')


class TestPerformance:
    """Performance tests"""
    
    def test_tariff_lookup_performance(self, mock_db):
        """Test tariff lookup is fast"""
        from adjudication_engine import TariffCache
        import time
        
        # Create larger tariff dataset
        from adjudication_engine import Tariff
        tariffs = []
        for i in range(5000):
            tariffs.append(Tariff(
                id=i+1,
                code=f'CODE-{i:04d}',
                description=f'Service {i}',
                rate=Decimal('100.00'),
                unit_of_measure='visit',
                category='medical',
                effective_date=date(2025, 1, 1),
                expiry_date=None,
                max_quantity=None,
                max_amount=None,
                is_active=True
            ))
        
        # Load into cache
        cache = TariffCache()
        cache.load_tariffs(tariffs)
        
        # Test lookup performance
        today = date.today()
        start_time = time.time()
        
        for i in range(1000):
            code = f'CODE-{i % 5000:04d}'
            tariff = cache.find_tariff(code, today)
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        # Should complete 1000 lookups in under 0.1 seconds
        assert elapsed < 0.1, f"Lookups took {elapsed:.3f}s"
    
    def test_bill_processing_performance(self, mock_db):
        """Test processing 60 line items is fast"""
        from adjudication_engine import (
            TariffCache, AdjudicationEngine, BillLineItem
        )
        import time
        
        # Setup
        cache = TariffCache()
        cache.load_tariffs(mock_db.tariffs)
        engine = AdjudicationEngine(cache)
        
        # Create bill with 60 items
        today = date.today()
        line_items = []
        for i in range(60):
            line_items.append(BillLineItem(
                line_number=i+1,
                service_code='MED-001',
                service_description='Consultation',
                service_date=today,
                quantity=Decimal('1'),
                unit_price=Decimal('150.00'),
                billed_amount=Decimal('150.00')
            ))
        
        # Process and measure time
        start_time = time.time()
        
        summary = engine.adjudicate_bill(
            bill_id='BILL-PERF',
            bill_date=today,
            customer_id='CUST-PERF',
            line_items=line_items
        )
        
        end_time = time.time()
        elapsed = end_time - start_time
        
        # Should complete in under 0.1 seconds
        assert elapsed < 0.1, f"Processing took {elapsed:.3f}s"
        assert summary.processing_time_ms < 100


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
