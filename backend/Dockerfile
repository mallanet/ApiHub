# Usamos una imagen de Python ligera
FROM python:3.11-slim

# Evitar que Python genere archivos .pyc y habilitar buffer de logs
ENV PYTHONDONTWRITEBYTECODE 1
ENV PYTHONUNBUFFERED 1

# Instalar dependencias del sistema para PostGIS y GeoDjango
RUN apt-get update && apt-get install -y \
    binutils \
    libproj-dev \
    gdal-bin \
    libgdal-dev \
    postgresql-client \
    netcat-openbsd \
    && rm -rf /var/lib/apt/lists/*

# Instalar Playwright y sus dependencias de navegador
RUN pip install playwright && playwright install --with-deps chromium

# Crear directorio de trabajo
WORKDIR /code

# Instalar dependencias de Python
COPY requirements.txt /code/
RUN pip install --no-cache-dir -r requirements.txt

# Copiar el resto del código
COPY . /code/

# Configurar entrypoint
COPY entrypoint.sh /entrypoint.sh
RUN chmod +x /entrypoint.sh

ENTRYPOINT ["/entrypoint.sh"]
