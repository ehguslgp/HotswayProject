# myapp1/mqtt_client.py

import paho.mqtt.client as mqtt
from django.conf import settings  # Django 설정 가져오기
from Accounts.models import Device
from datetime import datetime
import logging
import json
from Main.hotsway_main_function import mapToGrid, gridToMap

# systemd 서비스 등록 : /etc/systemd/system/mqtt_client.service
# 로거 인스턴스를 가져옵니다.
logger = logging.getLogger('Main')
# MQTT 서버 설정
MQTT_BROKER = settings.MQTT_BROKER
MQTT_PORT = settings.MQTT_PORT
MQTT_TOPIC = "device/status/groundTemp" #**Temp_ground 추가

def on_connect(client, userdata, flags, rc):
    print(f"Connected with result code {rc}")
    logger.debug(f"Connected with result code {rc}")
    client.subscribe(MQTT_TOPIC)

def on_message(client, userdata, msg):
    logger.debug(f"Message received: {msg.topic} {msg.payload.decode()}")
    print(f"Message received: {msg.payload.decode()}")
    
    try:
        data        = json.loads(msg.payload.decode())

        mac_address = data.get("mac_address")
        status      = data.get("status")
        ground_temp = data.get("ground_temp")
        latitude    = data.get("latitude")
        longitude   = data.get("longitude") 
        nx          = None
        ny          = None       
        # 유효성 검사
        if latitude is None or longitude is None:
            logger.warning("Latitude or Longitude is missing.")
        else:
            nx, ny = mapToGrid(latitude, longitude, code=0)

        #logger.info('MQTT 데이터 수신 - mac_address: %s, status: %s, ground_temp: %f, latitude: %d, longitude: %d', mac_address, status, ground_temp, latitude, longitude)


        # mac_address를 기준으로 객체를 찾습니다. 
        # 디바이스가 존재하지 않으면 Device.DoesNotExist 예외가 발생합니다.
        try:
            device = Device.objects.get(mac_address=mac_address)
        except Device.DoesNotExist:
            logger.warning(f"Device with mac_address {mac_address} does not exist.")

        # 디바이스가 존재하면 mac_address, status, ground_temp 등 정보를 업데이트합니다.
        device.mac_address  = mac_address
        device.status       = status
        device.ground_temp  = ground_temp
        device.latitude     = latitude
        device.longitude    = longitude
        device.nx           = nx
        device.ny           = ny
        device.last_checked = datetime.now()

        # 변경된 내용을 데이터베이스에 저장합니다.
        try:
            device.save()
            logger.info('device.last_checked : %s', device.last_checked)  # 로그 출력
        except Exception as e:
            logger.error(f"Error saving device data: {e}")


    except json.JSONDecodeError as e:
        print(f"JSON decode error: {e}")

def start_mqtt_client():
    client = mqtt.Client()
    client.on_connect = on_connect
    client.on_message = on_message
    
    client.connect(MQTT_BROKER, MQTT_PORT, 180)
    client.loop_forever()  # 클라이언트가 계속 실행되도록 설정
