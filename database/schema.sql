-- Bill Adjudication System Database Schema

-- ============================================
-- TARIFF TABLES
-- ============================================

-- Main tariff table (5000+ rows)
CREATE TABLE tariffs (
    id SERIAL PRIMARY KEY,
    code VARCHAR(50) NOT NULL,
    description TEXT NOT NULL,
    rate DECIMAL(10, 2) NOT NULL,
    unit_of_measure VARCHAR(20) NOT NULL, -- 'each', 'hour', 'visit', etc.
    category VARCHAR(50), -- 'medical', 'surgical', 'diagnostic', etc.
    modifier_codes VARCHAR(100), -- comma-separated modifier codes
    effective_date DATE NOT NULL,
    expiry_date DATE, -- NULL means no expiry
    max_quantity INTEGER, -- max allowed quantity per billing period
    max_amount DECIMAL(10, 2), -- max allowed amount
    is_active BOOLEAN DEFAULT TRUE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- Indexes for fast lookup
CREATE INDEX idx_tariffs_code ON tariffs(code);
CREATE INDEX idx_tariffs_code_active ON tariffs(code, is_active);
CREATE INDEX idx_tariffs_code_dates ON tariffs(code, effective_date, expiry_date);
CREATE INDEX idx_tariffs_category ON tariffs(category);
CREATE UNIQUE INDEX idx_tariffs_code_effective ON tariffs(code, effective_date);

-- ============================================
-- BILL TABLES
-- ============================================

-- Main bill header
CREATE TABLE bills (
    id SERIAL PRIMARY KEY,
    bill_number VARCHAR(50) UNIQUE NOT NULL,
    bill_date DATE NOT NULL,
    customer_id VARCHAR(50) NOT NULL,
    customer_name VARCHAR(200),
    provider_id VARCHAR(50),
    provider_name VARCHAR(200),
    total_billed_amount DECIMAL(12, 2) NOT NULL,
    total_approved_amount DECIMAL(12, 2),
    total_adjusted_amount DECIMAL(12, 2),
    total_rejected_amount DECIMAL(12, 2),
    status VARCHAR(20) NOT NULL DEFAULT 'pending', -- pending, adjudicated, rejected, manual_review
    adjudication_date TIMESTAMP,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_bills_number ON bills(bill_number);
CREATE INDEX idx_bills_customer ON bills(customer_id);
CREATE INDEX idx_bills_status ON bills(status);
CREATE INDEX idx_bills_date ON bills(bill_date);

-- Bill line items (60 rows per bill)
CREATE TABLE bill_line_items (
    id SERIAL PRIMARY KEY,
    bill_id INTEGER NOT NULL REFERENCES bills(id) ON DELETE CASCADE,
    line_number INTEGER NOT NULL,
    service_code VARCHAR(50) NOT NULL,
    service_description TEXT,
    service_date DATE,
    quantity DECIMAL(10, 2) NOT NULL,
    unit_price DECIMAL(10, 2) NOT NULL,
    billed_amount DECIMAL(10, 2) NOT NULL,
    
    -- Adjudication results
    adjudication_status VARCHAR(20), -- approved, adjusted, rejected, pending
    matched_tariff_id INTEGER REFERENCES tariffs(id),
    approved_amount DECIMAL(10, 2),
    adjusted_amount DECIMAL(10, 2),
    rejection_reason TEXT,
    
    -- Additional fields
    modifier_codes VARCHAR(100),
    place_of_service VARCHAR(10),
    diagnosis_codes TEXT,
    
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    CONSTRAINT unique_bill_line UNIQUE(bill_id, line_number)
);

CREATE INDEX idx_bill_items_bill_id ON bill_line_items(bill_id);
CREATE INDEX idx_bill_items_service_code ON bill_line_items(service_code);
CREATE INDEX idx_bill_items_status ON bill_line_items(adjudication_status);
CREATE INDEX idx_bill_items_tariff ON bill_line_items(matched_tariff_id);

-- ============================================
-- ADJUDICATION AUDIT TRAIL
-- ============================================

CREATE TABLE adjudication_audit (
    id SERIAL PRIMARY KEY,
    bill_id INTEGER NOT NULL REFERENCES bills(id),
    line_item_id INTEGER REFERENCES bill_line_items(id),
    action VARCHAR(50) NOT NULL, -- matched, approved, adjusted, rejected, manual_override
    original_amount DECIMAL(10, 2),
    final_amount DECIMAL(10, 2),
    tariff_id INTEGER REFERENCES tariffs(id),
    rule_applied VARCHAR(100),
    reason TEXT,
    performed_by VARCHAR(100), -- system or user ID
    performed_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

CREATE INDEX idx_audit_bill ON adjudication_audit(bill_id);
CREATE INDEX idx_audit_performed_at ON adjudication_audit(performed_at);

-- ============================================
-- BUSINESS RULES CONFIGURATION
-- ============================================

CREATE TABLE adjudication_rules (
    id SERIAL PRIMARY KEY,
    rule_name VARCHAR(100) NOT NULL UNIQUE,
    rule_type VARCHAR(50) NOT NULL, -- rate_validation, bundling, frequency, duplicate
    rule_config JSONB NOT NULL, -- flexible JSON configuration
    priority INTEGER DEFAULT 100,
    is_active BOOLEAN DEFAULT TRUE,
    description TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- ============================================
-- TARIFF BUNDLES (Optional - for complex bundling rules)
-- ============================================

CREATE TABLE tariff_bundles (
    id SERIAL PRIMARY KEY,
    bundle_code VARCHAR(50) NOT NULL UNIQUE,
    description TEXT,
    primary_tariff_id INTEGER REFERENCES tariffs(id),
    is_active BOOLEAN DEFAULT TRUE
);

CREATE TABLE bundle_components (
    id SERIAL PRIMARY KEY,
    bundle_id INTEGER REFERENCES tariff_bundles(id) ON DELETE CASCADE,
    tariff_id INTEGER REFERENCES tariffs(id),
    is_required BOOLEAN DEFAULT TRUE,
    UNIQUE(bundle_id, tariff_id)
);

-- ============================================
-- VIEWS FOR REPORTING
-- ============================================

-- Summary view of bill adjudication
CREATE VIEW v_bill_adjudication_summary AS
SELECT 
    b.id,
    b.bill_number,
    b.bill_date,
    b.customer_id,
    b.total_billed_amount,
    b.total_approved_amount,
    b.status,
    COUNT(bli.id) as total_line_items,
    COUNT(CASE WHEN bli.adjudication_status = 'approved' THEN 1 END) as approved_items,
    COUNT(CASE WHEN bli.adjudication_status = 'adjusted' THEN 1 END) as adjusted_items,
    COUNT(CASE WHEN bli.adjudication_status = 'rejected' THEN 1 END) as rejected_items,
    SUM(CASE WHEN bli.adjudication_status = 'approved' THEN bli.approved_amount ELSE 0 END) as total_approved,
    SUM(CASE WHEN bli.adjudication_status = 'adjusted' THEN bli.adjusted_amount ELSE 0 END) as total_adjusted,
    SUM(CASE WHEN bli.adjudication_status = 'rejected' THEN bli.billed_amount ELSE 0 END) as total_rejected
FROM bills b
LEFT JOIN bill_line_items bli ON b.id = bli.bill_id
GROUP BY b.id, b.bill_number, b.bill_date, b.customer_id, b.total_billed_amount, 
         b.total_approved_amount, b.status;

-- View for unmatched service codes
CREATE VIEW v_unmatched_service_codes AS
SELECT 
    bli.service_code,
    bli.service_description,
    COUNT(*) as occurrence_count,
    SUM(bli.billed_amount) as total_billed_amount,
    MIN(b.bill_date) as first_seen,
    MAX(b.bill_date) as last_seen
FROM bill_line_items bli
JOIN bills b ON bli.bill_id = b.id
WHERE bli.matched_tariff_id IS NULL
GROUP BY bli.service_code, bli.service_description
ORDER BY occurrence_count DESC;

-- ============================================
-- FUNCTIONS AND TRIGGERS
-- ============================================

-- Function to update bill totals after line item adjudication
CREATE OR REPLACE FUNCTION update_bill_totals()
RETURNS TRIGGER AS $$
BEGIN
    UPDATE bills
    SET 
        total_approved_amount = (
            SELECT COALESCE(SUM(approved_amount), 0)
            FROM bill_line_items
            WHERE bill_id = NEW.bill_id
        ),
        total_adjusted_amount = (
            SELECT COALESCE(SUM(adjusted_amount), 0)
            FROM bill_line_items
            WHERE bill_id = NEW.bill_id
        ),
        total_rejected_amount = (
            SELECT COALESCE(SUM(CASE WHEN adjudication_status = 'rejected' THEN billed_amount ELSE 0 END), 0)
            FROM bill_line_items
            WHERE bill_id = NEW.bill_id
        ),
        updated_at = CURRENT_TIMESTAMP
    WHERE id = NEW.bill_id;
    
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Trigger to auto-update bill totals
CREATE TRIGGER trg_update_bill_totals
AFTER INSERT OR UPDATE ON bill_line_items
FOR EACH ROW
EXECUTE FUNCTION update_bill_totals();

-- Function to update timestamp
CREATE OR REPLACE FUNCTION update_updated_at_column()
RETURNS TRIGGER AS $$
BEGIN
    NEW.updated_at = CURRENT_TIMESTAMP;
    RETURN NEW;
END;
$$ LANGUAGE plpgsql;

-- Apply updated_at trigger to all tables
CREATE TRIGGER trg_bills_updated_at BEFORE UPDATE ON bills
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_tariffs_updated_at BEFORE UPDATE ON tariffs
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();

CREATE TRIGGER trg_bill_line_items_updated_at BEFORE UPDATE ON bill_line_items
    FOR EACH ROW EXECUTE FUNCTION update_updated_at_column();
