"""
Example usage script for bill adjudication system
"""

import sys
from pathlib import Path

# Add src directory to path
sys.path.insert(0, str(Path(__file__).parent.parent / 'src'))

from datetime import date
from decimal import Decimal

# Example 1: Simple adjudication workflow
def example_simple_adjudication():
    """Example of adjudicating a simple bill"""
    print("=" * 60)
    print("EXAMPLE 1: Simple Bill Adjudication")
    print("=" * 60)
    
    from adjudication_engine import (
        Tariff, BillLineItem, TariffCache, AdjudicationEngine
    )
    
    # Step 1: Create sample tariffs (normally loaded from database)
    tariffs = [
        Tariff(
            id=1,
            code='MED-001',
            description='General Consultation',
            rate=Decimal('150.00'),
            unit_of_measure='visit',
            category='medical',
            effective_date=date(2025, 1, 1),
            expiry_date=None,
            max_quantity=None,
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
            effective_date=date(2025, 1, 1),
            expiry_date=None,
            max_quantity=None,
            max_amount=None,
            is_active=True
        )
    ]
    
    # Step 2: Load tariffs into cache
    cache = TariffCache()
    cache.load_tariffs(tariffs)
    print(f"✓ Loaded {cache.load_count} tariffs into cache")
    
    # Step 3: Create adjudication engine
    engine = AdjudicationEngine(cache)
    print("✓ Adjudication engine initialized")
    
    # Step 4: Create bill with line items
    today = date.today()
    line_items = [
        BillLineItem(
            line_number=1,
            service_code='MED-001',
            service_description='General Consultation',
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
        )
    ]
    
    print(f"\n✓ Created bill with {len(line_items)} line items")
    
    # Step 5: Adjudicate bill
    summary = engine.adjudicate_bill(
        bill_id='BILL-EXAMPLE-001',
        bill_date=today,
        customer_id='CUST-12345',
        line_items=line_items
    )
    
    # Step 6: Display results
    print("\n" + "=" * 60)
    print("ADJUDICATION RESULTS")
    print("=" * 60)
    print(f"Bill ID: {summary.bill_id}")
    print(f"Processing Time: {summary.processing_time_ms:.2f}ms")
    print(f"\nSummary:")
    print(f"  Total Billed:    ${summary.total_billed:>10.2f}")
    print(f"  Total Approved:  ${summary.total_approved:>10.2f}")
    print(f"  Total Adjusted:  ${summary.total_adjusted:>10.2f}")
    print(f"  Total Rejected:  ${summary.total_rejected:>10.2f}")
    print(f"\nBreakdown:")
    print(f"  Approved Items:  {summary.items_approved}")
    print(f"  Adjusted Items:  {summary.items_adjusted}")
    print(f"  Rejected Items:  {summary.items_rejected}")
    
    print("\nLine Item Details:")
    for result in summary.line_items:
        status_icon = "✓" if result.status == "approved" else "⚠" if result.status == "adjusted" else "✗"
        print(f"  {status_icon} Line {result.line_number}: {result.service_code} - "
              f"${result.billed_amount} → ${result.approved_amount} ({result.status})")


# Example 2: Bill with 60 line items
def example_large_bill():
    """Example of processing a bill with 60 line items"""
    print("\n\n" + "=" * 60)
    print("EXAMPLE 2: Large Bill with 60 Line Items")
    print("=" * 60)
    
    from adjudication_engine import (
        Tariff, BillLineItem, TariffCache, AdjudicationEngine
    )
    
    # Create tariffs
    tariffs = [
        Tariff(
            id=1, code='SVC-001', description='Service A',
            rate=Decimal('100.00'), unit_of_measure='each',
            category='services', effective_date=date(2025, 1, 1),
            expiry_date=None, max_quantity=None, max_amount=None,
            is_active=True
        ),
        Tariff(
            id=2, code='SVC-002', description='Service B',
            rate=Decimal('75.00'), unit_of_measure='each',
            category='services', effective_date=date(2025, 1, 1),
            expiry_date=None, max_quantity=None, max_amount=None,
            is_active=True
        ),
        Tariff(
            id=3, code='SVC-003', description='Service C',
            rate=Decimal('50.00'), unit_of_measure='each',
            category='services', effective_date=date(2025, 1, 1),
            expiry_date=None, max_quantity=None, max_amount=None,
            is_active=True
        )
    ]
    
    # Setup engine
    cache = TariffCache()
    cache.load_tariffs(tariffs)
    engine = AdjudicationEngine(cache)
    
    # Create 60 line items
    today = date.today()
    line_items = []
    
    for i in range(60):
        service_code = f'SVC-{(i % 3) + 1:03d}'
        line_items.append(BillLineItem(
            line_number=i+1,
            service_code=service_code,
            service_description=f'Service {i+1}',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('100.00'),
            billed_amount=Decimal('100.00')
        ))
    
    print(f"✓ Created bill with {len(line_items)} line items")
    
    # Adjudicate
    summary = engine.adjudicate_bill(
        bill_id='BILL-LARGE-001',
        bill_date=today,
        customer_id='CUST-99999',
        line_items=line_items
    )
    
    # Display results
    print("\n" + "=" * 60)
    print("ADJUDICATION RESULTS")
    print("=" * 60)
    print(f"Processing Time: {summary.processing_time_ms:.2f}ms")
    print(f"Average per line item: {summary.processing_time_ms/60:.2f}ms")
    print(f"\nProcessed {len(summary.line_items)} line items")
    print(f"  Approved: {summary.items_approved}")
    print(f"  Adjusted: {summary.items_adjusted}")
    print(f"  Rejected: {summary.items_rejected}")
    print(f"\nTotal Approved: ${summary.total_approved:.2f}")


# Example 3: Handling various scenarios
def example_mixed_scenarios():
    """Example with approved, adjusted, and rejected items"""
    print("\n\n" + "=" * 60)
    print("EXAMPLE 3: Mixed Scenarios (Approved, Adjusted, Rejected)")
    print("=" * 60)
    
    from adjudication_engine import (
        Tariff, BillLineItem, TariffCache, AdjudicationEngine
    )
    
    # Create tariffs
    tariffs = [
        Tariff(
            id=1, code='VALID-001', description='Valid Service',
            rate=Decimal('100.00'), unit_of_measure='visit',
            category='medical', effective_date=date(2025, 1, 1),
            expiry_date=None, max_quantity=None, max_amount=None,
            is_active=True
        )
    ]
    
    cache = TariffCache()
    cache.load_tariffs(tariffs)
    engine = AdjudicationEngine(cache)
    
    # Create line items with different scenarios
    today = date.today()
    line_items = [
        # Scenario 1: Approved (exact match)
        BillLineItem(
            line_number=1,
            service_code='VALID-001',
            service_description='Valid Service - Correct Rate',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('100.00'),
            billed_amount=Decimal('100.00')
        ),
        # Scenario 2: Adjusted (overcharged)
        BillLineItem(
            line_number=2,
            service_code='VALID-001',
            service_description='Valid Service - Overcharged',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('150.00'),
            billed_amount=Decimal('150.00')
        ),
        # Scenario 3: Rejected (invalid code)
        BillLineItem(
            line_number=3,
            service_code='INVALID-999',
            service_description='Unknown Service',
            service_date=today,
            quantity=Decimal('1'),
            unit_price=Decimal('200.00'),
            billed_amount=Decimal('200.00')
        ),
        # Scenario 4: Approved with quantity
        BillLineItem(
            line_number=4,
            service_code='VALID-001',
            service_description='Valid Service - Multiple Units',
            service_date=today,
            quantity=Decimal('3'),
            unit_price=Decimal('100.00'),
            billed_amount=Decimal('300.00')
        )
    ]
    
    # Adjudicate
    summary = engine.adjudicate_bill(
        bill_id='BILL-MIXED-001',
        bill_date=today,
        customer_id='CUST-55555',
        line_items=line_items
    )
    
    # Display detailed results
    print("\n" + "=" * 60)
    print("DETAILED LINE ITEM RESULTS")
    print("=" * 60)
    
    for result in summary.line_items:
        print(f"\nLine {result.line_number}: {result.service_code}")
        print(f"  Status: {result.status.upper()}")
        print(f"  Billed Amount: ${result.billed_amount:.2f}")
        print(f"  Approved Amount: ${result.approved_amount:.2f}")
        if result.adjusted_amount > 0:
            print(f"  Adjusted Amount: ${result.adjusted_amount:.2f}")
        if result.rejection_reason:
            print(f"  Reason: {result.rejection_reason}")
        print(f"  Rules Applied: {', '.join(result.rules_applied)}")
    
    print("\n" + "=" * 60)
    print("SUMMARY")
    print("=" * 60)
    print(f"Total Billed:    ${summary.total_billed:>10.2f}")
    print(f"Total Approved:  ${summary.total_approved:>10.2f} ({summary.items_approved} items)")
    print(f"Total Adjusted:  ${summary.total_adjusted:>10.2f} ({summary.items_adjusted} items)")
    print(f"Total Rejected:  ${summary.total_rejected:>10.2f} ({summary.items_rejected} items)")
    
    approval_rate = (summary.items_approved / len(summary.line_items)) * 100
    print(f"\nApproval Rate: {approval_rate:.1f}%")


# Example 4: Performance demonstration with 5000 tariffs
def example_performance():
    """Demonstrate performance with large tariff database"""
    print("\n\n" + "=" * 60)
    print("EXAMPLE 4: Performance with 5000 Tariffs")
    print("=" * 60)
    
    from adjudication_engine import Tariff, TariffCache
    import time
    
    # Create 5000 tariffs
    print("Creating 5000 tariff records...")
    tariffs = []
    for i in range(5000):
        tariffs.append(Tariff(
            id=i+1,
            code=f'CODE-{i:04d}',
            description=f'Service {i}',
            rate=Decimal('100.00'),
            unit_of_measure='visit',
            category=f'category_{i % 10}',
            effective_date=date(2025, 1, 1),
            expiry_date=None,
            max_quantity=None,
            max_amount=None,
            is_active=True
        ))
    
    # Load into cache and measure time
    cache = TariffCache()
    start_time = time.time()
    cache.load_tariffs(tariffs)
    load_time = (time.time() - start_time) * 1000
    
    print(f"✓ Loaded {cache.load_count} tariffs in {load_time:.2f}ms")
    
    # Test lookup performance
    print("\nTesting lookup performance...")
    today = date.today()
    
    start_time = time.time()
    for i in range(1000):
        code = f'CODE-{i % 5000:04d}'
        tariff = cache.find_tariff(code, today)
    lookup_time = (time.time() - start_time) * 1000
    
    print(f"✓ Performed 1000 lookups in {lookup_time:.2f}ms")
    print(f"  Average per lookup: {lookup_time/1000:.3f}ms")


if __name__ == '__main__':
    # Run all examples
    example_simple_adjudication()
    example_large_bill()
    example_mixed_scenarios()
    example_performance()
    
    print("\n\n" + "=" * 60)
    print("All examples completed successfully!")
    print("=" * 60)
