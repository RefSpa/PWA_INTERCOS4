# INTERCOS - Système de Réconciliation Intragroupe

[![Version](https://img.shields.io/badge/version-1.1.0-blue.svg)](https://github.com/your-org/intercos)
[![Status](https://img.shields.io/badge/status-production%20ready-green.svg)](https://github.com/your-org/intercos)
[![License](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)

## 📋 Table des Matières

- [Vue d'ensemble](#vue-densemble)
- [Architecture](#architecture)
- [Prérequis](#prérequis)
- [Installation](#installation)
- [Configuration](#configuration)
- [Développement](#développement)
- [Déploiement](#déploiement)
- [API Documentation](#api-documentation)
- [Tests](#tests)
- [Troubleshooting](#troubleshooting)
- [Contribuer](#contribuer)

## 🎯 Vue d'ensemble

INTERCOS est une application moderne de réconciliation intragroupe développée avec FastAPI (backend) et React (frontend). Elle permet aux entités d'un groupe de réconcilier leurs opérations internes de manière efficace et traçable.

### Fonctionnalités principales

- ✅ **Import de fichiers** - Support Excel/CSV avec validation en temps réel
- ✅ **Réconciliation automatique** - Matching intelligent basé sur référence et montant
- ✅ **Workflow déclaratif** - Gestion d'états (Brouillon → Soumise → Prête → Finale)
- ✅ **Tableau de bord** - Statistiques et indicateurs en temps réel
- ✅ **Audit complet** - Traçabilité de toutes les opérations
- ✅ **PWA Ready** - Application web progressive avec support hors-ligne
- ✅ **Multi-entités** - Gestion de plusieurs filiales simultanément

## 🏗 Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Frontend      │◄──►│    Backend      │◄──►│   Database      │
│   React PWA     │    │   FastAPI       │    │  SQL Server     │  
│   Port 3000     │    │   Port 8001     │    │   Port 1433     │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

### Stack Technique

**Frontend:**
- React 18 + TypeScript
- Vite (build tool)
- Tailwind CSS + Shadcn/UI
- Zustand (state management)
- React Router (navigation)
- PWA (Progressive Web App)

**Backend:**
- FastAPI (Python 3.11+)
- SQLAlchemy (ORM)
- SQL Server / SQLite (base de données)
- Pydantic (validation)
- Pandas (traitement données)
- JWT (authentification)

**Database:**
- **Production**: SQL Server (recommandé)
- **Développement**: SQLite (par défaut)
- **Alternative**: PostgreSQL, MySQL
- Collections/Tables: entities, periods, declarations, operations, audit_logs, users

## 📋 Prérequis

### Système
- **Node.js** >= 18.0.0
- **Python** >= 3.11
- **SQL Server** >= 2019 (ou SQLite pour dev)
- **Yarn** (gestionnaire de paquets)

### Outils de développement
- Git
- VS Code (recommandé)
- SQL Server Management Studio (SSMS)
- Postman/Insomnia (test API)

## 🚀 Installation

### 1. Cloner le projet

```bash
git clone https://github.com/your-org/intercos.git
cd intercos
```

### 2. Configuration de l'environnement

#### Backend
```bash
cd backend

# Créer un environnement virtuel
python -m venv .venv

# Activer l'environnement virtuel
# Sur Linux/Mac:
source .venv/bin/activate
# Sur Windows:
.venv\Scripts\activate

# Installer les dépendances
pip install -r requirements.txt
```

#### Frontend
```bash
cd frontend

# Installer les dépendances
yarn install
```

### 3. Configuration de la base de données

#### Installation SQL Server

**SQL Server sur Windows:**
1. Télécharger SQL Server Express depuis [Microsoft](https://www.microsoft.com/sql-server/sql-server-downloads)
2. Installer avec authentification mixte
3. Noter le mot de passe SA

**SQL Server sur Linux (Ubuntu):**
```bash
# Ajouter le repository Microsoft
curl -fsSL https://packages.microsoft.com/keys/microsoft.asc | sudo apt-key add -
sudo add-apt-repository "$(curl -fsSL https://packages.microsoft.com/config/ubuntu/20.04/mssql-server-2019.list)"

# Installer SQL Server
sudo apt-get update
sudo apt-get install -y mssql-server

# Configurer SQL Server
sudo /opt/mssql/bin/mssql-conf setup

# Installer les outils SQL Server
sudo apt-get install -y mssql-tools unixodbc-dev
```

**Docker SQL Server:**
```bash
docker run -e "ACCEPT_EULA=Y" -e "MSSQL_SA_PASSWORD=YourPassword123!" \
   -p 1433:1433 --name sql-server \
   -d mcr.microsoft.com/mssql/server:2022-latest
```

#### Création de la base de données
```bash
# Exécuter le script de création
sqlcmd -S localhost -U sa -P YourPassword123! -i backend/create_database.sql
```

#### Alternative SQLite (développement)
```bash
# Aucune installation requise, SQLite est inclus avec Python
# La base sera créée automatiquement au premier démarrage
```

## ⚙️ Configuration

### Variables d'environnement

#### Backend (.env)
```bash
# /backend/.env

# Production SQL Server
DATABASE_URL=mssql+pyodbc://sa:YourPassword123!@localhost:1433/IntercosBD?driver=ODBC+Driver+17+for+SQL+Server

# Alternative SQLite pour développement  
# DATABASE_URL=sqlite:///./intercos.db

DB_NAME=IntercosBD
CORS_ORIGINS=http://localhost:3000,http://localhost:5173
SECRET_KEY=your-super-secret-key-change-in-production
ACCESS_TOKEN_EXPIRE_MINUTES=1440
DEBUG=true
```

#### Frontend (.env)
```bash
# /frontend/.env
REACT_APP_BACKEND_URL=http://localhost:8001
REACT_APP_VERSION=1.1.0
REACT_APP_ENVIRONMENT=development
```

### Configuration avancée

#### Backend (config.py)
```python
class Settings(BaseSettings):
    APP_NAME: str = "INTERCOS API"
    VERSION: str = "1.1.0"
    DEBUG: bool = True
    
    # Database
    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./intercos.db")
    
    # Security
    SECRET_KEY: str = os.getenv("SECRET_KEY", "change-in-production")
    ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 60 * 24
    
    # Business rules
    RECONCILIATION_TOLERANCE: float = 0.01  # 1 centime
    DEFAULT_CURRENCY: str = "MAD"
    MAX_FILE_SIZE: int = 10 * 1024 * 1024  # 10MB
```

## 💻 Développement

### Démarrage des services

#### 1. SQL Server
```bash
# SQL Server sur Linux
sudo systemctl start mssql-server

# Docker
docker start sql-server

# Windows: Démarrer via Services Windows
```

#### 2. Backend
```bash
cd backend
source .venv/bin/activate  # Linux/Mac
# ou .venv\Scripts\activate  # Windows

# Démarrage en mode développement
uvicorn server:app --host 0.0.0.0 --port 8001 --reload
```

#### 3. Frontend
```bash
cd frontend
yarn dev
```

### Scripts disponibles

#### Backend
```bash
# Démarrage développement
python server.py

# Tests
python -m pytest

# Linting
flake8 .

# Format code
black .
```

#### Frontend
```bash
# Démarrage développement
yarn dev

# Build production
yarn build

# Preview build
yarn preview

# Tests
yarn test

# Linting
yarn lint

# Format code
yarn format
```

### Structure des dossiers

```
intercos/
├── backend/
│   ├── app/
│   │   ├── models/          # Modèles de données
│   │   ├── schemas/         # Schémas Pydantic
│   │   ├── services/        # Logique métier
│   │   └── core/           # Configuration et utilitaires
│   ├── server.py           # Point d'entrée FastAPI
│   ├── requirements.txt    # Dépendances Python
│   └── .env               # Variables d'environnement
├── frontend/
│   ├── src/
│   │   ├── components/     # Composants React
│   │   ├── pages/         # Pages de l'application
│   │   ├── services/      # Services API
│   │   ├── store/         # État global (Zustand)
│   │   └── hooks/         # Hooks personnalisés
│   ├── public/            # Assets statiques
│   ├── package.json       # Dépendances Node.js
│   └── .env              # Variables d'environnement
└── README.md
```

## 🚀 Déploiement

### Déploiement avec Docker

#### 1. Docker Compose (Recommandé)

```yaml
# docker-compose.yml
version: '3.8'

services:
  mongodb:
    image: mongo:5.0
    container_name: intercos-mongo
    restart: unless-stopped
    environment:
      MONGO_INITDB_ROOT_USERNAME: admin
      MONGO_INITDB_ROOT_PASSWORD: password123
    ports:
      - "27017:27017"
    volumes:
      - mongodb_data:/data/db

  backend:
    build: ./backend
    container_name: intercos-backend
    restart: unless-stopped
    environment:
      MONGO_URL: mongodb://admin:password123@mongodb:27017
      DB_NAME: intercos_prod
    ports:
      - "8001:8001"
    depends_on:
      - mongodb

  frontend:
    build: ./frontend
    container_name: intercos-frontend
    restart: unless-stopped
    environment:
      REACT_APP_BACKEND_URL: http://localhost:8001
    ports:
      - "3000:3000"
    depends_on:
      - backend

volumes:
  mongodb_data:
```

#### 2. Dockerfiles

**Backend Dockerfile:**
```dockerfile
# backend/Dockerfile
FROM python:3.11-slim

WORKDIR /app

# Installer les dépendances système
RUN apt-get update && apt-get install -y \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copier et installer les dépendances Python
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copier le code source
COPY . .

# Exposer le port
EXPOSE 8001

# Commande de démarrage
CMD ["uvicorn", "server:app", "--host", "0.0.0.0", "--port", "8001"]
```

**Frontend Dockerfile:**
```dockerfile
# frontend/Dockerfile
FROM node:18-alpine as build

WORKDIR /app

# Copier les fichiers de dépendances
COPY package.json yarn.lock ./

# Installer les dépendances
RUN yarn install --frozen-lockfile

# Copier le code source
COPY . .

# Build de production
RUN yarn build

# Stage de production avec Nginx
FROM nginx:alpine

# Copier les fichiers buildés
COPY --from=build /app/dist /usr/share/nginx/html

# Copier la configuration Nginx
COPY nginx.conf /etc/nginx/nginx.conf

EXPOSE 80

CMD ["nginx", "-g", "daemon off;"]
```

#### 3. Déploiement
```bash
# Build et démarrage
docker-compose up --build -d

# Vérification des logs
docker-compose logs -f

# Arrêt des services
docker-compose down
```

### Déploiement manuel

#### Backend
```bash
cd backend

# Installation des dépendances
pip install -r requirements.txt

# Variables d'environnement production
export MONGO_URL=mongodb://prod-server:27017
export DB_NAME=intercos_prod
export DEBUG=false

# Démarrage avec Gunicorn
gunicorn server:app -w 4 -k uvicorn.workers.UvicornWorker -b 0.0.0.0:8001
```

#### Frontend
```bash
cd frontend

# Build de production
yarn build

# Servir avec un serveur web (Nginx/Apache)
# Les fichiers sont dans le dossier dist/
```

### Configuration Nginx

```nginx
# /etc/nginx/sites-available/intercos
server {
    listen 80;
    server_name your-domain.com;

    # Frontend
    location / {
        root /var/www/intercos/frontend/dist;
        try_files $uri $uri/ /index.html;
    }

    # Backend API
    location /api/ {
        proxy_pass http://localhost:8001;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }
}
```

## 📚 API Documentation

### Endpoints principaux

#### Authentification
```http
POST /api/auth/login
Content-Type: application/json

{
  "username": "admin",
  "password": "password",
  "entity": "ENT_001"
}
```

#### Opérations
```http
# Récupérer les opérations
GET /api/rows?periode=2024-01&entite=ENT_001

# Créer une opération
POST /api/rows
Content-Type: application/json

{
  "declaration_id": "decl-001",
  "contrepartie": "ENT_002",
  "reference": "REF-001",
  "montantLocal": 1000.00
}
```

#### Import de fichiers
```http
POST /api/import
Content-Type: multipart/form-data

file: [fichier.xlsx]
entity: "ENT_001"
period: "2024-01"
```

#### Réconciliation
```http
POST /api/reconcile
Content-Type: application/json

{
  "entityA": "ENT_001",
  "entityB": "ENT_002",
  "period": "2024-01"
}
```

### Documentation interactive

Une fois le backend démarré, accédez à :
- **Swagger UI**: `http://localhost:8001/docs`
- **ReDoc**: `http://localhost:8001/redoc`

## 🧪 Tests

### Backend
```bash
cd backend

# Tests unitaires
python -m pytest tests/ -v

# Tests avec couverture
python -m pytest tests/ --cov=app --cov-report=html

# Tests d'intégration
python -m pytest tests/integration/ -v
```

### Frontend
```bash
cd frontend

# Tests unitaires
yarn test

# Tests avec couverture
yarn test:coverage

# Tests end-to-end
yarn test:e2e
```

### Tests manuels

#### Scénarios de test

1. **Authentification**
   - Login avec différents profils (Filiale, Siège, Direction)
   - Sélection d'entité pour le rôle Filiale
   - Déconnexion

2. **Import de fichiers**
   - Upload fichier Excel/CSV valide
   - Gestion des erreurs de validation
   - Correction des lignes avec erreurs

3. **Réconciliation**
   - Réconciliation entre deux entités
   - Visualisation des écarts
   - Acceptation des matches

4. **Dashboard**
   - Affichage des statistiques
   - Filtrage par entité/période
   - Alerts et notifications

## 🔧 Troubleshooting

### Problèmes courants

#### Backend ne démarre pas
```bash
# Vérifier Python et dépendances
python --version
pip list

# Vérifier MongoDB
mongosh --host localhost:27017

# Logs détaillés
uvicorn server:app --log-level debug
```

#### Frontend ne charge pas
```bash
# Vérifier Node.js et dépendances
node --version
yarn --version

# Nettoyer le cache
yarn cache clean
rm -rf node_modules
yarn install

# Vérifier les variables d'environnement
echo $REACT_APP_BACKEND_URL
```

#### Erreurs de connexion API
```bash
# Vérifier le backend
curl http://localhost:8001/api/health

# Vérifier les CORS
curl -H "Origin: http://localhost:3000" \
     -H "Access-Control-Request-Method: POST" \
     -H "Access-Control-Request-Headers: X-Requested-With" \
     -X OPTIONS \
     http://localhost:8001/api/auth/login
```

#### Problèmes MongoDB
```bash
# Vérifier le service
sudo systemctl status mongodb

# Logs MongoDB
sudo tail -f /var/log/mongodb/mongod.log

# Connexion directe
mongosh mongodb://localhost:27017/intercos_prod
```

### Logs et Monitoring

#### Backend
```python
# Configuration logging
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.FileHandler('app.log'),
        logging.StreamHandler()
    ]
)
```

#### Frontend
Browser DevTools → Console pour les logs JavaScript

### Performance

#### Optimisations Backend
```python
# Connection pooling MongoDB
client = AsyncIOMotorClient(
    mongo_url,
    maxPoolSize=10,
    minPoolSize=5
)

# Cache avec Redis (optionnel)
@lru_cache(maxsize=128)
def get_cached_data(key: str):
    return expensive_operation(key)
```

#### Optimisations Frontend
```typescript
// Lazy loading des composants
const Dashboard = lazy(() => import('./pages/Dashboard'))

// Memoization des calculs lourds
const expensiveValue = useMemo(() => {
  return heavyCalculation(data)
}, [data])
```

## 🤝 Contribuer

### Workflow de développement

1. **Fork** le projet
2. **Créer une branche** pour votre fonctionnalité
   ```bash
   git checkout -b feature/nouvelle-fonctionnalite
   ```
3. **Commit** vos changements
   ```bash
   git commit -am 'Ajout nouvelle fonctionnalité'
   ```
4. **Push** vers la branche
   ```bash
   git push origin feature/nouvelle-fonctionnalite
   ```
5. **Créer une Pull Request**

### Standards de code

#### Backend (Python)
- **PEP 8** pour le style
- **Type hints** obligatoires
- **Docstrings** pour les fonctions publiques
- **Tests** pour chaque nouvelle fonctionnalité

```python
def calculate_reconciliation(
    entity_a: str, 
    entity_b: str, 
    period: str
) -> ReconciliationResult:
    """
    Calcule la réconciliation entre deux entités.
    
    Args:
        entity_a: Code de la première entité
        entity_b: Code de la seconde entité  
        period: Période de réconciliation (YYYY-MM)
        
    Returns:
        Résultat de la réconciliation avec matches et écarts
    """
    pass
```

#### Frontend (TypeScript)
- **ESLint** + **Prettier** pour le style
- **Types TypeScript** stricts
- **Components fonctionnels** avec hooks
- **Tests React Testing Library**

```typescript
interface ReconciliationProps {
  entityA: string
  entityB: string
  period: string
  onComplete: (result: ReconciliationResult) => void
}

const ReconciliationComponent: React.FC<ReconciliationProps> = ({
  entityA,
  entityB,
  period,
  onComplete
}) => {
  // Component logic
}
```

### Commit Messages

Format : `type(scope): description`

Types :
- `feat`: Nouvelle fonctionnalité
- `fix`: Correction de bug
- `docs`: Documentation
- `style`: Formatage
- `refactor`: Refactoring
- `test`: Tests
- `chore`: Maintenance

Exemples :
```
feat(api): ajout endpoint réconciliation
fix(ui): correction affichage tableau
docs(readme): mise à jour installation
```

## 📄 License

Ce projet est sous licence MIT. Voir le fichier [LICENSE](LICENSE) pour plus de détails.

## 📞 Support

- **Documentation**: Ce README et la doc API
- **Issues**: [GitHub Issues](https://github.com/your-org/intercos/issues)
- **Email**: support@intercos.com
- **Wiki**: [GitHub Wiki](https://github.com/your-org/intercos/wiki)

## 📈 Roadmap

### Version 1.2 (T1 2025)
- [ ] API GraphQL
- [ ] Export Excel avancé
- [ ] Notifications temps réel
- [ ] Multi-tenancy

### Version 1.3 (T2 2025)
- [ ] Machine Learning pour le matching
- [ ] API mobile
- [ ] Intégration ERP
- [ ] Reporting avancé

---

**Développé avec ❤️ par l'équipe INTERCOS**

*Dernière mise à jour: Décembre 2024*
