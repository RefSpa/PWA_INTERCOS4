# Configuration SQL Server pour INTERCOS

## 🎯 Vue d'ensemble

INTERCOS a été migré de MongoDB vers SQL Server pour bénéficier :
- **ACID complet** pour les transactions financières
- **Requêtes SQL complexes** pour la réconciliation
- **Performance** sur les gros volumes de données
- **Intégration** dans les environnements Microsoft

## 📋 Modèle de base de données

### Tables principales

```sql
-- Entités du groupe
entities (
    code VARCHAR(10) PRIMARY KEY,
    name VARCHAR(100),
    currency VARCHAR(3),
    active BIT
)

-- Périodes comptables
periods (
    period_id VARCHAR(7) PRIMARY KEY, -- Format: 2025-01
    cutoff_date DATETIME2,
    status VARCHAR(20), -- OPEN, CLOSED, FROZEN
    opened_by VARCHAR(50),
    closed_by VARCHAR(50)
)

-- Déclarations d'entités
declarations (
    id UNIQUEIDENTIFIER PRIMARY KEY,
    entity_code VARCHAR(10) REFERENCES entities(code),
    period_id VARCHAR(7) REFERENCES periods(period_id),
    status VARCHAR(20), -- DRAFT, SUBMITTED, RECONCILING, FINAL
    version INTEGER,
    submitted_at DATETIME2,
    submitted_by VARCHAR(50)
)

-- Opérations intragroupe
operations (
    id UNIQUEIDENTIFIER PRIMARY KEY,
    declaration_id UNIQUEIDENTIFIER REFERENCES declarations(id),
    counterpart_code VARCHAR(10) REFERENCES entities(code),
    reference VARCHAR(50),
    flow_nature VARCHAR(50),
    local_account VARCHAR(20),
    group_account VARCHAR(20),
    document_date DATE,
    amount_local DECIMAL(15,2),
    currency VARCHAR(3),
    exchange_rate DECIMAL(10,4),
    amount_mad DECIMAL(15,2),
    comment TEXT,
    is_reconciled BIT
)

-- Logs d'audit
audit_logs (
    id UNIQUEIDENTIFIER PRIMARY KEY,
    user_id VARCHAR(50),
    action VARCHAR(50),
    entity_code VARCHAR(10),
    description TEXT,
    metadata_json TEXT,
    timestamp DATETIME2
)

-- Utilisateurs
users (
    id UNIQUEIDENTIFIER PRIMARY KEY,
    username VARCHAR(50) UNIQUE,
    email VARCHAR(100) UNIQUE,
    hashed_password VARCHAR(255),
    entity_code VARCHAR(10) REFERENCES entities(code),
    role VARCHAR(20),
    is_active BIT
)
```

## 🚀 Installation et Configuration

### Option 1: SQL Server Express (Gratuit)

#### Windows
1. Télécharger SQL Server Express depuis [Microsoft](https://www.microsoft.com/sql-server/sql-server-downloads)
2. Installer avec authentification mixte
3. Configurer un mot de passe pour l'utilisateur `sa`

#### Linux (Ubuntu/CentOS)
```bash
# Ubuntu
curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | sudo apt-key add -
sudo add-apt-repository "$(curl -fsSL https://packages.microsoft.com/config/ubuntu/20.04/mssql-server-2019.list)"
sudo apt-get update
sudo apt-get install -y mssql-server

# Configuration
sudo /opt/mssql/bin/mssql-conf setup

# Outils SQL Server
sudo apt-get install -y mssql-tools unixodbc-dev
echo 'export PATH="$PATH:/opt/mssql-tools/bin"' >> ~/.bashrc
source ~/.bashrc
```

### Option 2: Docker (Recommandé pour développement)

```bash
# Démarrer SQL Server en conteneur
docker run -e "ACCEPT_EULA=Y" \
  -e "MSSQL_SA_PASSWORD=YourPassword123!" \
  -p 1433:1433 \
  --name intercos-sqlserver \
  --restart unless-stopped \
  -d mcr.microsoft.com/mssql/server:2022-latest

# Vérifier que le conteneur fonctionne
docker ps
docker logs intercos-sqlserver
```

### Option 3: Docker Compose complet

```bash
# Utiliser le fichier docker-compose.sqlserver.yml fourni
docker-compose -f docker-compose.sqlserver.yml up -d
```

## 🔧 Configuration de l'application

### Variables d'environnement

```bash
# /backend/.env
DATABASE_URL=mssql+pyodbc://sa:YourPassword123!@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server
DB_NAME=IntercosBD
```

### Chaînes de connexion alternatives

```bash
# SQL Server avec instance nommée
DATABASE_URL=mssql+pyodbc://sa:password@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server&TrustServerCertificate=yes

# SQL Server avec Windows Authentication (Linux avec Kerberos)
DATABASE_URL=mssql+pyodbc://server/database?driver=ODBC+Driver+17+for+SQL+Server&trusted_connection=yes

# Azure SQL Database
DATABASE_URL=mssql+pyodbc://username:password@server.database.windows.net:1433/database?driver=ODBC+Driver+17+for+SQL+Server
```

## 📊 Création de la base de données

### Script automatique
```bash
# Exécuter le script de création fourni
sqlcmd -S localhost -U sa -P YourPassword123! -i backend/create_database.sql

# Ou via Docker
docker exec -it intercos-sqlserver /opt/mssql-tools/bin/sqlcmd \
  -S localhost -U sa -P YourPassword123! \
  -Q "CREATE DATABASE IntercosBD"
```

### Création manuelle
```sql
-- Se connecter à SQL Server et exécuter :
CREATE DATABASE IntercosBD;
GO

USE IntercosBD;
GO

-- Exécuter ensuite le contenu de create_database.sql
```

## 🔄 Migration depuis MongoDB

Si vous avez des données existantes dans MongoDB :

```bash
# Utiliser le script de migration fourni
cd backend
python migrate_to_sqlserver.py
```

Le script migrera automatiquement :
- ✅ Entités et périodes
- ✅ Déclarations existantes  
- ✅ Opérations et leurs données
- ✅ Logs d'audit
- ✅ Utilisateurs

## 🏃‍♂️ Démarrage de l'application

```bash
# Backend avec SQL Server
cd backend
python server.py

# L'application créera automatiquement les tables au démarrage
# Et insérera les données d'exemple si nécessaire
```

## 🧪 Tests et vérification

### Test de connexion
```bash
# Test de santé de l'API
curl http://localhost:8001/api/health

# Réponse attendue:
{
  "status": "healthy",
  "service": "INTERCOS API", 
  "version": "1.1.0",
  "database": "connected"
}
```

### Test des données
```sql
-- Vérifier les données d'exemple
USE IntercosBD;

SELECT COUNT(*) as entities_count FROM entities;
SELECT COUNT(*) as periods_count FROM periods;  
SELECT COUNT(*) as users_count FROM users;

-- Résultats attendus:
-- entities_count: 5
-- periods_count: 4  
-- users_count: 1
```

## 🔍 Surveillance et maintenance

### Requêtes utiles
```sql
-- Statistiques par entité
SELECT 
    e.name,
    COUNT(d.id) as declarations_count,
    COUNT(o.id) as operations_count
FROM entities e
LEFT JOIN declarations d ON e.code = d.entity_code
LEFT JOIN operations o ON d.id = o.declaration_id
GROUP BY e.code, e.name;

-- Top 10 des opérations par montant
SELECT TOP 10
    o.reference,
    e1.name as entity,
    e2.name as counterpart,
    o.amount_mad
FROM operations o
JOIN declarations d ON o.declaration_id = d.id
JOIN entities e1 ON d.entity_code = e1.code
JOIN entities e2 ON o.counterpart_code = e2.code
ORDER BY o.amount_mad DESC;

-- Audit des dernières actions
SELECT TOP 20
    al.action,
    al.user_id,
    e.name as entity,
    al.description,
    al.timestamp
FROM audit_logs al
LEFT JOIN entities e ON al.entity_code = e.code
ORDER BY al.timestamp DESC;
```

### Performance
```sql
-- Index pour la réconciliation (déjà créé)
CREATE INDEX idx_operations_reconciliation 
ON operations(counterpart_code, reference, amount_mad);

-- Index pour les recherches par période
CREATE INDEX idx_declarations_period_status
ON declarations(period_id, status, entity_code);
```

## 🚨 Troubleshooting

### Erreurs courantes

#### 1. "Can't connect to SQL Server"
```bash
# Vérifier que SQL Server fonctionne
sudo systemctl status mssql-server  # Linux
# ou
services.msc  # Windows

# Tester la connexion
sqlcmd -S localhost -U sa -P YourPassword123!
```

#### 2. "Driver not found"
```bash
# Installer le driver ODBC
# Ubuntu
sudo apt-get install unixodbc-dev

# CentOS/RHEL
sudo yum install unixODBC-devel
```

#### 3. "Authentication failed"
```bash
# Vérifier les credentials dans .env
# S'assurer que l'utilisateur 'sa' est activé
sqlcmd -S localhost -U sa -P YourPassword123! -Q "SELECT @@VERSION"
```

#### 4. "Database does not exist"
```bash
# Créer la base de données
sqlcmd -S localhost -U sa -P YourPassword123! -Q "CREATE DATABASE IntercosBD"
```

### Logs et diagnostic
```bash
# Logs SQL Server (Linux)
sudo tail -f /var/log/mssql/errorlog

# Logs de l'application
tail -f /var/log/supervisor/backend.err.log

# Activer les logs SQL dans l'application
export DEBUG=true
```

## 🔒 Sécurité en production

### Configuration sécurisée
```sql
-- Désactiver sa si utilisation d'un compte dédié
ALTER LOGIN sa DISABLE;

-- Créer un utilisateur dédié
CREATE LOGIN intercos_user WITH PASSWORD = 'ComplexPassword123!';
CREATE USER intercos_user FOR LOGIN intercos_user;

-- Accorder les permissions minimales
ALTER ROLE db_datareader ADD MEMBER intercos_user;
ALTER ROLE db_datawriter ADD MEMBER intercos_user;
```

### Chaîne de connexion sécurisée
```bash
DATABASE_URL=mssql+pyodbc://intercos_user:ComplexPassword123!@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server&TrustServerCertificate=yes
```

## 📈 Évolutions futures

### Fonctionnalités SQL Server avancées
- **Partitioning** pour les gros volumes
- **Columnstore Index** pour l'analytique
- **In-Memory OLTP** pour les performances
- **Always Encrypted** pour la sécurité
- **SQL Server Agent** pour les tâches automatisées

### Haute disponibilité
- **Always On Availability Groups**
- **SQL Server Failover Cluster**
- **Azure SQL Database** pour le cloud

---

**Support**: Pour toute question sur la configuration SQL Server, consulter la [documentation Microsoft](https://docs.microsoft.com/sql-server/) ou créer une issue GitHub.