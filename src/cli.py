"""
Command-line interface for bill adjudication system
"""

import argparse
import sys
from decimal import Decimal
from datetime import date, datetime
import json

def main():
    parser = argparse.ArgumentParser(
        description='Bill Adjudication System CLI',
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="""
Examples:
  # Adjudicate a bill
  python cli.py adjudicate --bill-id 123

  # Search tariffs
  python cli.py tariffs --code MED-001

  # Generate report
  python cli.py report --start-date 2025-01-01 --end-date 2025-12-31
        """
    )
    
    subparsers = parser.add_subparsers(dest='command', help='Available commands')
    
    # Adjudicate command
    adjudicate_parser = subparsers.add_parser('adjudicate', help='Adjudicate a bill')
    adjudicate_parser.add_argument('--bill-id', type=int, required=True, help='Bill ID')
    adjudicate_parser.add_argument('--output', choices=['json', 'text'], default='text', help='Output format')
    
    # Tariffs command
    tariffs_parser = subparsers.add_parser('tariffs', help='Search tariffs')
    tariffs_parser.add_argument('--code', help='Tariff code to search')
    tariffs_parser.add_argument('--category', help='Category to filter')
    tariffs_parser.add_argument('--limit', type=int, default=10, help='Max results')
    
    # Report command
    report_parser = subparsers.add_parser('report', help='Generate adjudication report')
    report_parser.add_argument('--start-date', type=str, help='Start date (YYYY-MM-DD)')
    report_parser.add_argument('--end-date', type=str, help='End date (YYYY-MM-DD)')
    report_parser.add_argument('--output', choices=['json', 'csv'], default='json')
    
    # Load command
    load_parser = subparsers.add_parser('load', help='Load tariffs from file')
    load_parser.add_argument('--file', required=True, help='Path to tariff file (CSV/JSON)')
    
    args = parser.parse_args()
    
    if args.command == 'adjudicate':
        adjudicate_bill_cli(args)
    elif args.command == 'tariffs':
        search_tariffs_cli(args)
    elif args.command == 'report':
        generate_report_cli(args)
    elif args.command == 'load':
        load_tariffs_cli(args)
    else:
        parser.print_help()
        sys.exit(1)


def adjudicate_bill_cli(args):
    """CLI handler for bill adjudication"""
    import os
    from database import AdjudicationService
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("Error: DATABASE_URL environment variable not set")
        sys.exit(1)
    
    service = AdjudicationService(database_url)
    
    try:
        result = service.adjudicate_bill(args.bill_id)
        
        if args.output == 'json':
            print(json.dumps(result, indent=2, default=str))
        else:
            print(f"Bill: {result['bill_id']}")
            print(f"Status: {result['status']}")
            print("\nSummary:")
            for key, value in result['summary'].items():
                print(f"  {key}: {value}")
    
    except Exception as e:
        print(f"Error: {e}")
        sys.exit(1)


def search_tariffs_cli(args):
    """CLI handler for tariff search"""
    import os
    from database import DatabaseConnection
    
    database_url = os.getenv('DATABASE_URL')
    if not database_url:
        print("Error: DATABASE_URL environment variable not set")
        sys.exit(1)
    
    with DatabaseConnection(database_url) as db:
        with db.conn.cursor() as cursor:
            query = "SELECT code, description, rate, category FROM tariffs WHERE is_active = true"
            params = []
            
            if args.code:
                query += " AND code ILIKE %s"
                params.append(f"%{args.code}%")
            
            if args.category:
                query += " AND category = %s"
                params.append(args.category)
            
            query += f" LIMIT {args.limit}"
            
            cursor.execute(query, params)
            rows = cursor.fetchall()
            
            print(f"Found {len(rows)} tariffs:\n")
            for row in rows:
                print(f"{row[0]:<15} {row[1]:<40} ${row[2]:<10.2f} {row[3]}")


def generate_report_cli(args):
    """CLI handler for report generation"""
    print("Report generation not yet implemented")
    # TODO: Implement report generation


def load_tariffs_cli(args):
    """CLI handler for loading tariffs from file"""
    print("Tariff loading not yet implemented")
    # TODO: Implement tariff loading from CSV/JSON


if __name__ == '__main__':
    main()
