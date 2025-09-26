# 프로젝트 루트의 __init__.py

from __future__ import absolute_import, unicode_literals
from .celery import app as celery_app


"""
__init__.py 파일은 Python 패키지에서 해당 디렉토리를 패키지로 인식하게 해주는 역할을 합니다.
Django 프로젝트에서는 다음 두 위치에 __init__.py 파일이 있습니다

앱 디렉토리 안의 __init__.py: 각 Django 앱이 Python 패키지로 인식되도록 합니다.
프로젝트 루트 디렉토리의 __init__.py: 이 파일은 Django 프로젝트 전체를 Python 패키지로 인식하게 합니다. 
이 위치에 celery.py 파일을 import하여 Celery 작업을 실행할 수 있도록 설정합니다.
celery.py 파일에서 정의한 Celery 인스턴스(app)를 이 프로젝트 루트의 __init__.py에 import함으로써 Django 프로젝트가 로드될 때 Celery가 자동으로 설정되고 사용할 수 있게 됩니다.
"""

__all__ = ('celery_app',)
