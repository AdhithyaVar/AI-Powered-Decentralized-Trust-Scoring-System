-- Trust Scoring System Database Schema
-- PostgreSQL Database Initialization

-- Drop existing tables if they exist
DROP TABLE IF EXISTS communications CASCADE;
DROP TABLE IF EXISTS trust_scores CASCADE;
DROP TABLE IF EXISTS projects CASCADE;
DROP TABLE IF EXISTS users CASCADE;

-- Create Users Table
CREATE TABLE users (
    id SERIAL PRIMARY KEY,
    email VARCHAR(255) UNIQUE NOT NULL,
    username VARCHAR(50) UNIQUE NOT NULL,
    hashed_password VARCHAR(255) NOT NULL,
    full_name VARCHAR(100),
    user_type VARCHAR(20) NOT NULL CHECK (user_type IN ('freelancer', 'client')),
    profile_completeness FLOAT DEFAULT 0.0,
    is_verified BOOLEAN DEFAULT FALSE,
    is_active BOOLEAN DEFAULT TRUE,
    total_projects INTEGER DEFAULT 0,
    completed_projects INTEGER DEFAULT 0,
    avg_rating FLOAT DEFAULT 0.0,
    response_time_hours FLOAT DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE,
    last_active TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create Projects Table
CREATE TABLE projects (
    id SERIAL PRIMARY KEY,
    freelancer_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    client_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    title VARCHAR(200) NOT NULL,
    description TEXT,
    project_value FLOAT DEFAULT 0.0,
    status VARCHAR(20) DEFAULT 'pending' CHECK (status IN ('pending', 'in_progress', 'completed', 'disputed', 'cancelled')),
    deadline_days INTEGER NOT NULL,
    completion_time_days FLOAT,
    delivered_on_time BOOLEAN DEFAULT FALSE,
    quality_rating FLOAT,
    communication_rating FLOAT,
    dispute_raised BOOLEAN DEFAULT FALSE,
    dispute_resolved BOOLEAN DEFAULT FALSE,
    dispute_resolution TEXT,
    revision_requests INTEGER DEFAULT 0,
    messages_exchanged INTEGER DEFAULT 0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP WITH TIME ZONE,
    completed_at TIMESTAMP WITH TIME ZONE,
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Create Trust Scores Table
CREATE TABLE trust_scores (
    id SERIAL PRIMARY KEY,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    trust_score FLOAT NOT NULL,
    confidence FLOAT DEFAULT 0.0,
    score_category VARCHAR(50),
    communication_score FLOAT DEFAULT 0.0,
    quality_score FLOAT DEFAULT 0.0,
    timeliness_score FLOAT DEFAULT 0.0,
    reliability_score FLOAT DEFAULT 0.0,
    fraud_risk_score FLOAT DEFAULT 0.0,
    fraud_risk_level VARCHAR(20),
    is_suspicious BOOLEAN DEFAULT FALSE,
    blockchain_hash VARCHAR(255),
    blockchain_verified BOOLEAN DEFAULT FALSE,
    model_version VARCHAR(20) DEFAULT '1.0',
    model_used VARCHAR(50),
    explanation JSONB,
    processing_time_ms FLOAT DEFAULT 0.0,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP WITH TIME ZONE
);

-- Create Communications Table
CREATE TABLE communications (
    id SERIAL PRIMARY KEY,
    project_id INTEGER REFERENCES projects(id) ON DELETE CASCADE,
    user_id INTEGER REFERENCES users(id) ON DELETE CASCADE,
    message TEXT NOT NULL,
    sentiment VARCHAR(20),
    sentiment_confidence FLOAT DEFAULT 0.0,
    response_time_hours FLOAT,
    created_at TIMESTAMP WITH TIME ZONE DEFAULT CURRENT_TIMESTAMP
);

-- Create Indexes for Performance
CREATE INDEX idx_users_email ON users(email);
CREATE INDEX idx_users_username ON users(username);
CREATE INDEX idx_users_user_type ON users(user_type);

CREATE INDEX idx_projects_freelancer ON projects(freelancer_id);
CREATE INDEX idx_projects_client ON projects(client_id);
CREATE INDEX idx_projects_status ON projects(status);

CREATE INDEX idx_trust_scores_user ON trust_scores(user_id);
CREATE INDEX idx_trust_scores_created ON trust_scores(created_at);

CREATE INDEX idx_communications_project ON communications(project_id);
CREATE INDEX idx_communications_user ON communications(user_id);

-- C-3 Fix: add payment_delayed column that was missing from the schema
-- (SQLAlchemy model references it; without this column the feature extractor
--  always falls back to the 0.05 industry baseline)
ALTER TABLE projects ADD COLUMN IF NOT EXISTS payment_delayed BOOLEAN DEFAULT FALSE;

-- Database initialization complete
-- No demo data - clean slate for production use
COMMIT;

-- Display initialization status
SELECT '✅ Database schema created successfully!' as message;
SELECT '📊 Tables: users, projects, trust_scores, communications' as info;
SELECT '🔐 Ready for user registration and data' as status;
