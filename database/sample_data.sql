-- Sample Data for Bill Adjudication System

-- ============================================
-- SAMPLE TARIFF DATA (representing 5000 rows)
-- ============================================

-- Medical Services
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date, max_quantity) VALUES
('MED-001', 'General Consultation', 150.00, 'visit', 'medical', '2025-01-01', 10),
('MED-002', 'Follow-up Consultation', 100.00, 'visit', 'medical', '2025-01-01', 20),
('MED-003', 'Emergency Consultation', 300.00, 'visit', 'medical', '2025-01-01', 5),
('MED-004', 'Specialist Consultation', 250.00, 'visit', 'medical', '2025-01-01', 8),
('MED-005', 'Telemedicine Consultation', 75.00, 'visit', 'medical', '2025-01-01', 50);

-- Diagnostic Services
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date) VALUES
('DIA-001', 'Complete Blood Count (CBC)', 50.00, 'test', 'diagnostic', '2025-01-01'),
('DIA-002', 'Lipid Profile', 80.00, 'test', 'diagnostic', '2025-01-01'),
('DIA-003', 'Blood Glucose Test', 30.00, 'test', 'diagnostic', '2025-01-01'),
('DIA-004', 'X-Ray Chest PA View', 120.00, 'image', 'diagnostic', '2025-01-01'),
('DIA-005', 'ECG 12 Lead', 100.00, 'test', 'diagnostic', '2025-01-01'),
('DIA-006', 'Ultrasound Abdomen', 200.00, 'image', 'diagnostic', '2025-01-01'),
('DIA-007', 'CT Scan Head', 800.00, 'image', 'diagnostic', '2025-01-01'),
('DIA-008', 'MRI Brain', 1500.00, 'image', 'diagnostic', '2025-01-01'),
('DIA-009', 'Thyroid Function Test', 150.00, 'panel', 'diagnostic', '2025-01-01'),
('DIA-010', 'Liver Function Test', 120.00, 'panel', 'diagnostic', '2025-01-01');

-- Surgical Services
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date, max_amount) VALUES
('SUR-001', 'Appendectomy', 5000.00, 'procedure', 'surgical', '2025-01-01', 8000.00),
('SUR-002', 'Hernia Repair', 4500.00, 'procedure', 'surgical', '2025-01-01', 7000.00),
('SUR-003', 'Cataract Surgery', 3000.00, 'procedure', 'surgical', '2025-01-01', 5000.00),
('SUR-004', 'Joint Replacement', 15000.00, 'procedure', 'surgical', '2025-01-01', 25000.00),
('SUR-005', 'Cardiac Bypass', 50000.00, 'procedure', 'surgical', '2025-01-01', 80000.00);

-- Pharmacy Services
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date) VALUES
('PHR-001', 'Antibiotics - Amoxicillin 500mg', 5.00, 'tablet', 'pharmacy', '2025-01-01'),
('PHR-002', 'Painkiller - Ibuprofen 400mg', 2.00, 'tablet', 'pharmacy', '2025-01-01'),
('PHR-003', 'Antacid - Omeprazole 20mg', 3.00, 'capsule', 'pharmacy', '2025-01-01'),
('PHR-004', 'Blood Pressure - Amlodipine 5mg', 4.00, 'tablet', 'pharmacy', '2025-01-01'),
('PHR-005', 'Diabetes - Metformin 500mg', 3.50, 'tablet', 'pharmacy', '2025-01-01');

-- Therapy Services
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date) VALUES
('THR-001', 'Physical Therapy Session', 80.00, 'session', 'therapy', '2025-01-01'),
('THR-002', 'Occupational Therapy', 90.00, 'session', 'therapy', '2025-01-01'),
('THR-003', 'Speech Therapy', 85.00, 'session', 'therapy', '2025-01-01'),
('THR-004', 'Psychotherapy Session', 150.00, 'session', 'therapy', '2025-01-01'),
('THR-005', 'Dialysis Treatment', 500.00, 'session', 'therapy', '2025-01-01');

-- Room and Board
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date) VALUES
('ROM-001', 'General Ward Bed Per Day', 200.00, 'day', 'accommodation', '2025-01-01'),
('ROM-002', 'Private Room Per Day', 500.00, 'day', 'accommodation', '2025-01-01'),
('ROM-003', 'ICU Bed Per Day', 2000.00, 'day', 'accommodation', '2025-01-01'),
('ROM-004', 'Emergency Room Charge', 300.00, 'visit', 'accommodation', '2025-01-01'),
('ROM-005', 'Operating Room Per Hour', 1000.00, 'hour', 'accommodation', '2025-01-01');

-- Additional common services (to reach 5000 rows, you would generate more variations)
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date) VALUES
('LAB-001', 'Urinalysis Complete', 40.00, 'test', 'laboratory', '2025-01-01'),
('LAB-002', 'Stool Examination', 35.00, 'test', 'laboratory', '2025-01-01'),
('LAB-003', 'HIV Test', 100.00, 'test', 'laboratory', '2025-01-01'),
('LAB-004', 'Hepatitis Panel', 200.00, 'panel', 'laboratory', '2025-01-01'),
('LAB-005', 'Pregnancy Test', 25.00, 'test', 'laboratory', '2025-01-01');

-- Add some expired tariffs for testing date validation
INSERT INTO tariffs (code, description, rate, unit_of_measure, category, effective_date, expiry_date, is_active) VALUES
('OLD-001', 'Deprecated Service 1', 100.00, 'visit', 'medical', '2023-01-01', '2024-12-31', false),
('OLD-002', 'Deprecated Service 2', 150.00, 'test', 'diagnostic', '2023-01-01', '2024-12-31', false);

-- ============================================
-- SAMPLE BILL DATA (representing bills with 60 line items)
-- ============================================

-- Bill 1: Comprehensive Medical Bill
INSERT INTO bills (bill_number, bill_date, customer_id, customer_name, total_billed_amount, status) 
VALUES ('BILL-2025-001', '2025-12-15', 'CUST-12345', 'John Doe', 8500.00, 'pending');

-- Get the bill_id for inserting line items
DO $$
DECLARE
    v_bill_id INTEGER;
BEGIN
    SELECT id INTO v_bill_id FROM bills WHERE bill_number = 'BILL-2025-001';
    
    -- Insert 60 line items for this bill
    -- Medical consultations
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 1, 'MED-001', 'General Consultation', '2025-12-15', 1, 150.00, 150.00),
    (v_bill_id, 2, 'MED-002', 'Follow-up Consultation', '2025-12-15', 2, 100.00, 200.00),
    (v_bill_id, 3, 'MED-004', 'Specialist Consultation', '2025-12-15', 1, 250.00, 250.00);
    
    -- Diagnostic tests
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 4, 'DIA-001', 'Complete Blood Count', '2025-12-15', 1, 50.00, 50.00),
    (v_bill_id, 5, 'DIA-002', 'Lipid Profile', '2025-12-15', 1, 80.00, 80.00),
    (v_bill_id, 6, 'DIA-003', 'Blood Glucose Test', '2025-12-15', 1, 30.00, 30.00),
    (v_bill_id, 7, 'DIA-004', 'X-Ray Chest', '2025-12-15', 1, 120.00, 120.00),
    (v_bill_id, 8, 'DIA-005', 'ECG 12 Lead', '2025-12-15', 1, 100.00, 100.00),
    (v_bill_id, 9, 'DIA-006', 'Ultrasound Abdomen', '2025-12-15', 1, 200.00, 200.00),
    (v_bill_id, 10, 'DIA-009', 'Thyroid Function Test', '2025-12-15', 1, 150.00, 150.00);
    
    -- Pharmacy items
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 11, 'PHR-001', 'Amoxicillin 500mg', '2025-12-15', 20, 5.00, 100.00),
    (v_bill_id, 12, 'PHR-002', 'Ibuprofen 400mg', '2025-12-15', 30, 2.00, 60.00),
    (v_bill_id, 13, 'PHR-003', 'Omeprazole 20mg', '2025-12-15', 14, 3.00, 42.00),
    (v_bill_id, 14, 'PHR-004', 'Amlodipine 5mg', '2025-12-15', 30, 4.00, 120.00),
    (v_bill_id, 15, 'PHR-005', 'Metformin 500mg', '2025-12-15', 60, 3.50, 210.00);
    
    -- Room charges
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 16, 'ROM-001', 'General Ward - Day 1', '2025-12-15', 1, 200.00, 200.00),
    (v_bill_id, 17, 'ROM-001', 'General Ward - Day 2', '2025-12-16', 1, 200.00, 200.00),
    (v_bill_id, 18, 'ROM-001', 'General Ward - Day 3', '2025-12-17', 1, 200.00, 200.00);
    
    -- Add more line items to reach 60 (varying services)
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 19, 'LAB-001', 'Urinalysis', '2025-12-15', 1, 40.00, 40.00),
    (v_bill_id, 20, 'LAB-002', 'Stool Exam', '2025-12-15', 1, 35.00, 35.00),
    (v_bill_id, 21, 'THR-001', 'Physical Therapy', '2025-12-15', 3, 80.00, 240.00);
    
    -- Add duplicate services (to test duplicate detection)
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 22, 'DIA-001', 'Complete Blood Count - Repeat', '2025-12-15', 1, 50.00, 50.00);
    
    -- Add invalid service code (for testing no-match scenario)
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 23, 'INVALID-001', 'Unknown Service', '2025-12-15', 1, 100.00, 100.00);
    
    -- Add overcharged item (price exceeds tariff)
    INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
    (v_bill_id, 24, 'MED-001', 'General Consultation - Overcharged', '2025-12-15', 1, 250.00, 250.00);
    
    -- Continue adding more items to reach approximately 60
    FOR i IN 25..60 LOOP
        INSERT INTO bill_line_items (bill_id, line_number, service_code, service_description, service_date, quantity, unit_price, billed_amount) VALUES
        (v_bill_id, i, 'PHR-002', 'Ibuprofen 400mg - Day ' || (i-24), '2025-12-15', 2, 2.00, 4.00);
    END LOOP;
    
END $$;

-- Bill 2: Surgical Bill
INSERT INTO bills (bill_number, bill_date, customer_id, customer_name, total_billed_amount, status) 
VALUES ('BILL-2025-002', '2025-12-20', 'CUST-67890', 'Jane Smith', 12500.00, 'pending');

-- ============================================
-- SAMPLE BUSINESS RULES
-- ============================================

INSERT INTO adjudication_rules (rule_name, rule_type, rule_config, priority, description) VALUES
('max_rate_check', 'rate_validation', 
 '{"action": "adjust", "threshold": 1.0}'::jsonb, 
 100, 'Ensure billed amount does not exceed tariff rate'),

('duplicate_same_day', 'duplicate', 
 '{"timeframe": "same_day", "action": "reject_duplicate"}'::jsonb, 
 90, 'Reject duplicate charges for same service on same day'),

('consultation_frequency', 'frequency', 
 '{"max_per_month": 10, "service_category": "medical"}'::jsonb, 
 80, 'Limit medical consultations to 10 per month'),

('expired_tariff_check', 'date_validation', 
 '{"action": "reject", "check_expiry": true}'::jsonb, 
 95, 'Reject services billed with expired tariff codes');

-- ============================================
-- SAMPLE BUNDLE RULES
-- ============================================

INSERT INTO tariff_bundles (bundle_code, description, is_active) VALUES
('BUNDLE-CHECKUP', 'Annual Health Checkup Package', true),
('BUNDLE-MATERNITY', 'Maternity Care Package', true);

-- Add bundle components (example)
INSERT INTO bundle_components (bundle_id, tariff_id, is_required) 
SELECT 
    (SELECT id FROM tariff_bundles WHERE bundle_code = 'BUNDLE-CHECKUP'),
    id,
    true
FROM tariffs 
WHERE code IN ('MED-001', 'DIA-001', 'DIA-002', 'DIA-003', 'DIA-005');
