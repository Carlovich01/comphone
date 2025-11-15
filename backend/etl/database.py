"""
Configuración de la base de datos MySQL con soporte asíncrono.
"""
from databases import Database

# Configuración de conexión a MySQL
DB_USER = "root"
DB_PASSWORD = "1234"
DB_HOST = "localhost"
DB_PORT = "3307"
DB_NAME = "comphonedb"

# Connection string para aiomysql
DATABASE_URL = f"mysql+aiomysql://{DB_USER}:{DB_PASSWORD}@{DB_HOST}:{DB_PORT}/{DB_NAME}"

# Instancia global de la base de datos
db = Database(DATABASE_URL)


async def connect_db():
    """Conecta a la base de datos."""
    await db.connect()
    print(f"✅ Conectado a la base de datos: {DB_NAME}")


async def disconnect_db():
    """Desconecta de la base de datos."""
    await db.disconnect()
    print("✅ Desconectado de la base de datos")
