Goatphone Sistema de comparación de celulares

EQUIPO N° 15: PROGOAT
Delgado Maria del Rosario
Diaz Carlos Emanuel
Gianello Ramiro Valentin
Leo Julieta Adriana 

Pasos para ejecutar el Programa

Base de datos MySQL 
Ejecutar script BD_CON_DATOS_YA_SCRAPEADOS.sql
o sino BD_SIN_DATOS.sql en mysql workbench En carpeta config archivo settings.py se encuentra la configuracion de la cadena de conexion a la base de datos, modificar segun su necesidad.

Scrapers 
Ejecutar cargar_datos_mySQL en carpeta etl python 

Carpeta Backend

Crear entorno virtual python -m venv venv

Activar entorno virtual Windows .\venv\Scripts\Activate.ps1 MacOs Linux venv/bin/activate

se abrira en  http://localhost:8000/

Instalar requerimientos pip install -r requirements.txt

Ejecutar 
python main.py

Carpeta frontend

npm install 
npm run dev

se abrira en  http://localhost:5173/
