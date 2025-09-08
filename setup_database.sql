-- Israeli Price Comparison Database Setup
-- Run this script to create the database and user

-- Connect as superuser (postgres) and run these commands:

-- Create database
CREATE DATABASE price_compare 
    WITH 
    OWNER = postgres
    ENCODING = 'UTF8'
    LC_COLLATE = 'en_US.UTF-8'
    LC_CTYPE = 'en_US.UTF-8'
    TABLESPACE = pg_default
    CONNECTION LIMIT = -1;

-- Create user (optional - you can use existing postgres user)
-- CREATE USER price_sync_user WITH PASSWORD 'your_secure_password';
-- GRANT CONNECT ON DATABASE price_compare TO price_sync_user;
-- GRANT USAGE ON SCHEMA public TO price_sync_user;
-- GRANT CREATE ON SCHEMA public TO price_sync_user;

-- Connect to the price_compare database and the tables will be created automatically
-- by the Python application when it first runs

COMMENT ON DATABASE price_compare IS 'Israeli supermarket price comparison data from government portal';