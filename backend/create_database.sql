-- Script de création de la base de données INTERCOS pour SQL Server
-- Exécuter ce script en tant qu'administrateur SQL Server

-- Créer la base de données
IF NOT EXISTS (SELECT name FROM sys.databases WHERE name = 'IntercosBD')
BEGIN
    CREATE DATABASE IntercosBD;
END
GO

USE IntercosBD;
GO

-- Table des entités
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='entities' AND xtype='U')
BEGIN
    CREATE TABLE entities (
        code VARCHAR(10) PRIMARY KEY,
        name VARCHAR(100) NOT NULL,
        currency VARCHAR(3) DEFAULT 'MAD',
        active BIT DEFAULT 1,
        created_at DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- Table des périodes
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='periods' AND xtype='U')
BEGIN
    CREATE TABLE periods (
        period_id VARCHAR(7) PRIMARY KEY, -- Format: 2025-07
        cutoff_date DATETIME2,
        status VARCHAR(20) DEFAULT 'OPEN', -- OPEN, CLOSED, FROZEN
        opened_by VARCHAR(50),
        closed_by VARCHAR(50),
        created_at DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- Table des utilisateurs
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='users' AND xtype='U')
BEGIN
    CREATE TABLE users (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        username VARCHAR(50) UNIQUE NOT NULL,
        email VARCHAR(100) UNIQUE NOT NULL,
        hashed_password VARCHAR(255) NOT NULL,
        entity_code VARCHAR(10) REFERENCES entities(code),
        role VARCHAR(20) DEFAULT 'user',
        is_active BIT DEFAULT 1,
        created_at DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- Table des déclarations
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='declarations' AND xtype='U')
BEGIN
    CREATE TABLE declarations (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        entity_code VARCHAR(10) NOT NULL REFERENCES entities(code),
        period_id VARCHAR(7) NOT NULL REFERENCES periods(period_id),
        status VARCHAR(20) DEFAULT 'DRAFT', -- DRAFT, SUBMITTED, RECONCILING, FINAL
        version INTEGER DEFAULT 1,
        submitted_at DATETIME2,
        submitted_by VARCHAR(50),
        created_at DATETIME2 DEFAULT GETDATE(),
        updated_at DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- Table des opérations
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='operations' AND xtype='U')
BEGIN
    CREATE TABLE operations (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        declaration_id UNIQUEIDENTIFIER NOT NULL REFERENCES declarations(id) ON DELETE CASCADE,
        counterpart_code VARCHAR(10) NOT NULL REFERENCES entities(code),
        reference VARCHAR(50),
        flow_nature VARCHAR(50),
        local_account VARCHAR(20),
        group_account VARCHAR(20),
        document_date DATE,
        amount_local DECIMAL(15,2),
        currency VARCHAR(3) DEFAULT 'MAD',
        exchange_rate DECIMAL(10,4) DEFAULT 1.0,
        amount_mad DECIMAL(15,2),
        comment TEXT,
        is_reconciled BIT DEFAULT 0,
        created_at DATETIME2 DEFAULT GETDATE(),
        updated_at DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- Table des logs d'audit
IF NOT EXISTS (SELECT * FROM sysobjects WHERE name='audit_logs' AND xtype='U')
BEGIN
    CREATE TABLE audit_logs (
        id UNIQUEIDENTIFIER PRIMARY KEY DEFAULT NEWID(),
        user_id VARCHAR(50),
        action VARCHAR(50),
        entity_code VARCHAR(10),
        resource_type VARCHAR(50),
        resource_id VARCHAR(50),
        description TEXT,
        metadata TEXT, -- JSON string
        timestamp DATETIME2 DEFAULT GETDATE()
    );
END
GO

-- Index pour les performances sur les réconciliations
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_operations_reconciliation')
BEGIN
    CREATE INDEX idx_operations_reconciliation 
    ON operations(counterpart_code, reference, amount_mad);
END
GO

-- Index pour les recherches par entité et période
IF NOT EXISTS (SELECT * FROM sys.indexes WHERE name = 'idx_declarations_entity_period')
BEGIN
    CREATE INDEX idx_declarations_entity_period 
    ON declarations(entity_code, period_id, status);
END
GO

-- Insérer des données d'exemple
IF NOT EXISTS (SELECT * FROM entities WHERE code = 'ENT_001')
BEGIN
    INSERT INTO entities (code, name, currency) VALUES 
    ('ENT_001', 'Filiale Maroc', 'MAD'),
    ('ENT_002', 'Filiale France', 'EUR'),
    ('ENT_003', 'Filiale Espagne', 'EUR'),
    ('ENT_004', 'Filiale Tunisie', 'TND'),
    ('ENT_005', 'Siège Social', 'MAD');
END
GO

IF NOT EXISTS (SELECT * FROM periods WHERE period_id = '2024-01')
BEGIN
    INSERT INTO periods (period_id, status, opened_by) VALUES 
    ('2024-01', 'CLOSED', 'admin'),
    ('2024-02', 'CLOSED', 'admin'),
    ('2024-12', 'OPEN', 'admin'),
    ('2025-01', 'OPEN', 'admin');
END
GO

IF NOT EXISTS (SELECT * FROM users WHERE username = 'admin')
BEGIN
    INSERT INTO users (username, email, hashed_password, entity_code, role) VALUES 
    ('admin', 'admin@intercos.com', '$2b$12$EixZaYVK1fsbw1ZfbX3OXePaWxn96p36WQoeG6Lruj3vjPGga31lW', 'ENT_001', 'admin');
END
GO

PRINT 'Base de données INTERCOS créée avec succès!';
PRINT 'Tables créées: entities, periods, users, declarations, operations, audit_logs';
PRINT 'Données d''exemple insérées.';
GO