import logging
from celery import shared_task
from Main.hotsway_main_function import get_baseTime, parse_response, extract_weather_data, generate_operation_history
# run_my_task가 정의된 파일에서 Main.views.pay를 import
from Main.views import control_device
import requests
import json
import time
import os
# Device 모델은 Accounts App에 정의되어 있으므로, Main App에서 사용할 수 있도록 import 합니다.
from Accounts.models import Device, OperationHistory
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))

# 로그 파일의 절대 경로 설정
log_file_path = os.path.join(BASE_DIR, 'logs', 'my_task_logfile.log')

# Logger 설정
logger = logging.getLogger('my_task_logger')
logger.setLevel(logging.DEBUG) # DEBUG, INFO .. 

# 파일 핸들러 및 포맷터 설정
file_handler = logging.FileHandler(log_file_path)
formatter = logging.Formatter('%(asctime)s - %(name)s - %(levelname)s - %(message)s')
file_handler.setFormatter(formatter)

# 핸들러를 로거에 추가
logger.addHandler(file_handler)

# 정오/자정에 기상청(data.go.kr) API 호출
# 1.Crontab(Add)
# 2.Add Crontab = Minute(s) - 30 / Hour(s) : 11,23 / 나머지 : *
# 3.Periodic Task 추가 : 방금 생성한 Crontab Schedule을 선택
@shared_task
def update_weather_data():
    logger.info("🌀 update_weather_data 시작")

    try:
        # baseDate/baseTime, operationDate/operationTime 설정 (최신 API 기준)
        baseDate, baseTime, operationDate, operationTime = get_baseTime()

        logger.info(f"🔎 요청 기준 시간 baseDate={baseDate}, baseTime={baseTime}, operationDate={operationDate}, operationTime={operationTime}")

        devices = Device.objects.all()
        for device in devices:
            logger.info(f"▶️ Device {device.mac_address} 처리 중")

            if device.weather_mode == '00':
                logger.info(f"⏩ {device.mac_address} 은 weather_mode=00 (OFF) 상태, 건너뜀")
                continue

            nx = device.nx if 0 < device.nx <= 149 else 55
            ny = device.ny if 0 < device.ny <= 253 else 127

            params = {
                'serviceKey': 'N0yZsmdLhw/fTrLZT4Br1sqOom9I5TIO+CcbsOqFpZF6LsDFjeFm0sk/Aw08pNxEtMWwnjFxck0fkU/UmuPy3w==',
                'pageNo': '1',
                'numOfRows': '580',
                'dataType': 'JSON',
                'base_date': baseDate,
                'base_time': baseTime,
                'nx': nx,
                'ny': ny
            }

            url = 'http://apis.data.go.kr/1360000/VilageFcstInfoService_2.0/getVilageFcst'

            for attempt in range(10):
                try:
                    response = requests.get(url, params=params, timeout=20)
                    logger.info(f"🌐 API 호출: {response.url}")
                    data, resultCode, resultMsg = parse_response(response.content)

                    if resultCode == '00':
                        weather_data = extract_weather_data(data, baseDate, baseTime, operationDate, operationTime)
                        logger.info(f"✅ 날씨 데이터 추출 완료, {len(weather_data)}개 항목")
                        generate_operation_history(weather_data, device.mac_address, device.ground_temp, device.weather_mode)
                        break
                    else:
                        logger.warning(f"⚠️ API 응답 실패: {resultMsg} (Code {resultCode}) 재시도 중... ({attempt+1}/10)")

                except Exception as e:
                    logger.error(f"🔥 요청 오류 발생: {e} ({attempt+1}/10)", exc_info=True)

                time.sleep(15)

            else:
                logger.error(f"❌ 최대 시도 횟수 초과, MAC {device.mac_address} SKIP")

    except Exception as e:
        logger.critical(f"💥 전체 작업 실패: {e}", exc_info=True)

    logger.info("✅ update_weather_data 종료")
# OperationHistory 에 등록된 Device 작업이력정보를 기준으로 Device 시작/종료시간 update 및 Device 제어명령전달(Esp32)
# 1.Crontab(Add)
# 2.Add Crontab = Minute(s) - 0 / 나머지 : *
# 3.Periodic Task 추가 : 방금 생성한 Crontab Schedule을 선택
@shared_task
def run_my_task():
    try:
        logger.info("run_my_task 시작..!")

        # 모든 Device 객체 순회
        devices = Device.objects.all()
        for device in devices:
            logger.info(f"Processing device: {device.mac_address}")

            # 'OFF:01' 또는 '사용자조작:05' 상태는 Skip.
            if device.weather_mode == '00' or device.weather_mode == '05' :
                continue

            # 현재 날짜와 시간을 가져오기
            now = datetime.now()

            # 만약 현재 분이 30분 이상이면 시간을 1시간 올림
            if now.minute >= 30:
                now = now + timedelta(hours=1)

            # 시간을 '00'으로 설정하여 가장 가까운 정시 구하기
            nowdate = now.strftime('%Y%m%d')
            nowtime = now.strftime('%H00')  # 시간 단위로 절사 (분을 '00'으로 설정)

            try:
                # 작업 1: OperationHistory 테이블 확인 및 Device 업데이트
                operation_history = OperationHistory.objects.filter(
                    mac_address=device.mac_address,
                    start_date=nowdate,
                    start_time=nowtime
                ).first()

                # 매 정시 기준 작업이력존재유무 확인결과 출력
                logger.info(f"nowdate: {nowdate}, nowtime: {nowtime}, operation_history: {operation_history}")

                if operation_history:
                    # Device 정보 업데이트
                    device.start_date = operation_history.start_date
                    device.start_time = operation_history.start_time
                    device.end_date = operation_history.end_date
                    device.end_time = operation_history.end_time
                    device.device_working_reason = operation_history.weather_mode
                    device.save()

                    operation_history.processed_at = datetime.now() # 내가 추가한부분 1
                    operation_history.save()                        # 내가 추가한부분 2
                    logger.info(f"Device {device.mac_address} 업데이트 완료")

                # 작업 2: Device ON 제어
                if device.start_date == nowdate and device.start_time == nowtime:
                    # Main/views.py 에서 정의
                    control_device(device.mac_address, "ON")
                    logger.info(f"Device {device.mac_address} ON")

                    
                    # device.status = 'ON' : control_device 를하게 되면 ESP32에서 정상처리시 해당 정보를 server로 전송. 

                # 작업 3: Device OFF 제어
                if device.end_date == nowdate and device.end_time == nowtime:
                    control_device(device.mac_address, "OFF")
                    logger.info(f"Device {device.mac_address} OFF")
                    # device.status = 'OFF' : control_device 를하게 되면 ESP32에서 정상처리시 해당 정보를 server로 전송. 

            except Exception as e:
                logger.error(f"Device {device.mac_address} 처리 중 오류 발생: {e}", exc_info=True)

    except Exception as e:
        logger.error(f"run_my_task 실행 중 오류 발생: {e}", exc_info=True)

    logger.info("run_my_task 완료")
