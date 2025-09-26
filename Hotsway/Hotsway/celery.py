from __future__ import absolute_import, unicode_literals
import os
from celery import Celery

# Django의 settings 모듈을 Celery의 기본 설정으로 사용하도록 설정
os.environ.setdefault('DJANGO_SETTINGS_MODULE', 'Hotsway.settings')

app = Celery('Hotsway')

# Django의 settings 모듈에서 설정을 가져와서 사용
app.config_from_object('django.conf:settings', namespace='CELERY')

# 등록된 Django 앱에서 task들을 로드합니다.
app.autodiscover_tasks()

