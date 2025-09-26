# Main/management/commands/start_mqtt_client.py

from django.core.management.base import BaseCommand
from Main.mqtt_client import start_mqtt_client  # MQTT 클라이언트 함수를 임포트

class Command(BaseCommand):
    help = 'Start MQTT client to receive messages'

    def handle(self, *args, **kwargs):
        start_mqtt_client()  # MQTT 클라이언트 시작
        self.stdout.write(self.style.SUCCESS('MQTT client started'))
