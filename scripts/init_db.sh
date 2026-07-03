#!/bin/bash
# Database Initialization Script

echo "🔧 Initializing Trust Scoring System Database..."

# Configuration
DB_NAME="trust_scoring_db"
DB_USER="postgres"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SQL_FILE="$SCRIPT_DIR/../database/migrations/init.sql"

# Check if PostgreSQL is running
if ! pg_isready -q; then
    echo "❌ PostgreSQL is not running. Please start PostgreSQL first."
    exit 1
fi

# Check if database exists
if psql -U $DB_USER -lqt | cut -d \| -f 1 | grep -qw $DB_NAME; then
    echo "⚠️  Database '$DB_NAME' already exists."
    read -p "Do you want to drop and recreate it? (y/N): " -n 1 -r
    echo
    if [[ $REPLY =~ ^[Yy]$ ]]; then
        echo "🗑️  Dropping existing database..."
        dropdb -U $DB_USER $DB_NAME
    else
        echo "❌ Aborted."
        exit 0
    fi
fi

# Create database
echo "📦 Creating database '$DB_NAME'..."
createdb -U $DB_USER $DB_NAME

if [ $? -ne 0 ]; then
    echo "❌ Failed to create database."
    exit 1
fi

# Run initialization script
echo "🚀 Running initialization script..."
psql -U $DB_USER -d $DB_NAME -f $SQL_FILE

if [ $? -eq 0 ]; then
    echo "✅ Database initialized successfully!"
    echo ""
    echo "📊 Test Credentials:"
    echo "   Username: johnfreelancer"
    echo "   Password: Test1234"
    echo ""
    echo "   Username: janeclient"
    echo "   Password: Test1234"
else
    echo "❌ Failed to initialize database."
    exit 1
fi
