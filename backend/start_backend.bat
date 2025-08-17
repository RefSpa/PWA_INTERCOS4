: Script batch pour Windows
:: Créer le fichier start_backend.bat

REM @echo off
REM cd /d D:\TAHA\PWA_INTERCOS4\backend

REM :: Créer environnement virtuel si n'existe pas
REM if not exist .venv (
    REM python -m venv .venv
REM )

REM :: Activer environnement virtuel
REM call .venv\Scripts\activate

REM :: Installer dépendances
REM pip install -r requirements.txt

REM :: Lancer le serveur
REM python server.py

REM Installer des versions plus récentes
pip install fastapi
pip install "uvicorn[standard]"
pip install sqlalchemy
pip install python-multipart
pip install pandas
pip install openpyxl
pip install pydantic
pip install python-dotenv
pip install passlib[bcrypt]
pip install python-jose[cryptography]
pip install pyodbc