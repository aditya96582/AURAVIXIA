-- ALH Medical Database Initialization

-- Create extensions
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- Create audit schema for sensitive operations
CREATE SCHEMA IF NOT EXISTS audit;

-- Set timezone
SET timezone = 'Asia/Kolkata';

-- Create indexes for performance
-- These will be created by SQLAlchemy, but we can add custom ones here

COMMENT ON DATABASE alh_medical IS 'ALH Medical Web App - Clinical Grade Database';