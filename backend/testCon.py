import pyodbc

conn = pyodbc.connect(
    "DRIVER={ODBC Driver 17 for SQL Server};"
    "SERVER=localhost,1433;"
    "DATABASE=IntercosBD;"
    "UID=sa;"
    "PWD=sadmin@2025;"
)
cursor = conn.cursor()
# cursor.execute("SELECT @@VERSION;")
cursor.execute("SELECT * From dbo.periods;")
print("Résultats : ")
print(cursor.fetchone())
