# Sistema de Gestión Hospitalaria

Sistema web para la gestión de pacientes, médicos, citas médicas y notas médicas, desarrollado con Flask y MongoDB.

## Tecnologías utilizadas

- **Backend**: Python 3.x, Flask
- **Base de datos**: MongoDB (PyMongo)
- **Generación de PDFs**: ReportLab
- **Templates**: Jinja2, HTML/CSS
- **Variables de entorno**: python-dotenv

## Funcionalidades

- Gestión completa de pacientes (registro, edición, eliminación)
- Registro de médicos con especialidad
- Agenda de citas médicas
- Notas médicas por paciente
- Exportación de historial médico en formato PDF
- Búsqueda de pacientes por nombre o DNI

## Requisitos previos

- Python 3.x
- MongoDB (instalado localmente o conexión remota)

## Instalación

1. Clona el repositorio:
   ```bash
   git clone https://github.com/armreyes-ucb/Hospital-Bases.git
   cd Hospital-Bases
   ```

2. Crea y activa un entorno virtual:
   ```bash
   python -m venv .venv
   # Windows
   .venv\Scripts\activate
   # Linux/Mac
   source .venv/bin/activate
   ```

3. Instala las dependencias:
   ```bash
   pip install -r requirements.txt
   ```

## Configuración de MongoDB

Crea un archivo `.env` en la raíz del proyecto con las siguientes variables:

```env
MONGO_URI=mongodb://localhost:27017/
MONGO_DATABASE=hospital_db
FLASK_SECRET_KEY=tu_clave_secreta
```

**Valores por defecto** (si no se configura el `.env`):
- `MONGO_URI`: `mongodb://localhost:27017/`
- `MONGO_DATABASE`: `hospital_db`

## Ejecutar la aplicación

```bash
python app.py
```

La aplicación estará disponible en: `http://localhost:4000`

## Estructura del proyecto

```
Hospital-Bases/
├── app.py              # Punto de entrada de la aplicación
├── config.py           # Configuración de variables de entorno
├── database.py         # Conexión a MongoDB
├── requirements.txt    # Dependencias del proyecto
├── models/             # Modelos de datos (Patient, MedicalNote)
├── routes/             # Rutas/Blueprints de Flask
│   ├── patients.py     # Rutas de pacientes
│   ├── doctors.py      # Rutas de médicos
│   ├── appointments.py # Rutas de citas
│   └── notes.py        # Rutas de notas médicas
├── templates/          # Plantillas HTML (Jinja2)
├── static/             # Archivos estáticos (CSS, imágenes)
└── utils/              # Utilidades (generación de PDF)
```

## Tablero Trello

[Ver tablero del proyecto en Trello](https://trello.com/b/Eod8LzBL/hospital-bases)

## Drive del Video

https://drive.google.com/drive/folders/1Kz3f7O3oa4FMmd0Wqjzn1o9J5Sx6nqVO?usp=sharing
