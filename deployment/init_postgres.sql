-- Nagpur Rural AI Village Simulator
-- PostgreSQL Database Initialization Script

-- Ensure UTF8 encoding
SET client_encoding = 'UTF8';

-- Enable extensions if supported
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- Log successful initialization
DO $$
BEGIN
    RAISE NOTICE 'Nagpur Rural Village Planning Database initialized successfully.';
END $$;
