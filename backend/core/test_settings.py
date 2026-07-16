import os
from pathlib import Path
from .settings import *

# Override GIS settings for tests to avoid GDAL dependency
INSTALLED_APPS = [app for app in INSTALLED_APPS if app != 'django.contrib.gis']
DATABASES = {
    'default': {
        'ENGINE': 'django.db.backends.sqlite3',
        'NAME': ':memory:',
    }
}
