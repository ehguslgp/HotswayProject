from datetime import datetime, timedelta
import requests
import json
import time  # time 모듈을 임포트합니다.
import math
import logging
from Accounts.models import Device, OperationHistory
import math
from datetime import datetime
from django.db.models import Q

logger = logging.getLogger('my_task_logger')

# 위경도 격자 NX, NY 변환시 전역변수 설정

NX = 149            ## X축 격자점 수
NY = 253            ## Y축 격자점 수

Re = 6371.00877     ##  지도반경
grid = 5.0          ##  격자간격 (km)
slat1 = 30.0        ##  표준위도 1
slat2 = 60.0        ##  표준위도 2
olon = 126.0        ##  기준점 경도
olat = 38.0         ##  기준점 위도
xo = 210 / grid     ##  기준점 X좌표
yo = 675 / grid     ##  기준점 Y좌표
first = 0

if first == 0 :
    PI = math.asin(1.0) * 2.0
    DEGRAD = PI/ 180.0
    RADDEG = 180.0 / PI


    re = Re / grid
    slat1 = slat1 * DEGRAD
    slat2 = slat2 * DEGRAD
    olon = olon * DEGRAD
    olat = olat * DEGRAD

    sn = math.tan(PI * 0.25 + slat2 * 0.5) / math.tan(PI * 0.25 + slat1 * 0.5)
    sn = math.log(math.cos(slat1) / math.cos(slat2)) / math.log(sn)
    sf = math.tan(PI * 0.25 + slat1 * 0.5)
    sf = math.pow(sf, sn) * math.cos(slat1) / sn
    ro = math.tan(PI * 0.25 + olat * 0.5)
    ro = re * sf / math.pow(ro, sn)
    first = 1

# 위/경도 -> 격자 NX, NY 변환
def mapToGrid(lat, lon, code = 0 ):
    if not lat or lat == 0 or not lon or lon == 0:
        lat, lon = 37.5665, 126.9780 #위도경도 값 안들어오면 서울중심으로 만들어벌임

    ra = math.tan(PI * 0.25 + lat * DEGRAD * 0.5)
    ra = re * sf / pow(ra, sn)
    theta = lon * DEGRAD - olon
    if theta > PI :
        theta -= 2.0 * PI
    if theta < -PI :
        theta += 2.0 * PI
    theta *= sn
    x = (ra * math.sin(theta)) + xo
    y = (ro - ra * math.cos(theta)) + yo
    x = int(x + 1.5)
    y = int(y + 1.5)
    return x, y

# 격자 NX, NY 변환 -> 위/경도
def gridToMap(x, y, code = 1):
    x = x - 1
    y = y - 1
    xn = x - xo
    yn = ro - y + yo
    ra = math.sqrt(xn * xn + yn * yn)
    if sn < 0.0 :
        ra = -ra
    alat = math.pow((re * sf / ra), (1.0 / sn))
    alat = 2.0 * math.atan(alat) - PI * 0.5
    if math.fabs(xn) <= 0.0 :
        theta = 0.0
    else :
        if math.fabs(yn) <= 0.0 :
            theta = PI * 0.5
            if xn < 0.0 :
                theta = -theta
        else :
            theta = math.atan2(xn, yn)
    alon = theta / sn + olon
    lat = alat * RADDEG
    lon = alon * RADDEG

    return lat, lon

# 0. API 호출 시간에 맞는 매개변수 결정 [아침 : 1100, 저녁 : 2300]
def get_baseTime():
    """
    하루 8회 (0200, 0500, ..., 2300)에 맞춰 가장 가까운 이전 시점을 기준으로 baseTime을 설정한다.
    """
    now = datetime.now()
    
    # 지정된 시간대
    hour_list = [2, 5, 8, 11, 14, 17, 20, 23]
    
    # 현재 시간에서 가장 가까운 이전 기준 시간 찾기
    closest_hour = max([h for h in hour_list if h <= now.hour])
    
    baseDate = now.strftime('%Y%m%d')
    if now.hour < 2:
        # 새벽 0~1시는 전날 23시 기준
        baseDate = (now - timedelta(days=1)).strftime('%Y%m%d')
        baseTime = '2300'
    else:
        baseTime = f'{closest_hour:02}00'
    
    # operationDate는 현재 날짜 기준
    operationDate = now.strftime('%Y%m%d')
    operationTime = baseTime

    return baseDate, baseTime, operationDate, operationTime

# 1. Header에서 resultMsg와 resultCode 추출
def parse_response(response_content):
    try:
        data = json.loads(response_content)
    except json.JSONDecodeError as e:
        logger.error(f"JSON 디코딩 오류: {e}")
        raise ValueError("응답 데이터가 올바른 JSON 형식이 아닙니다.")

    # header 부분에서 resultCode와 resultMsg 추출
    header = data.get('response', {}).get('header', {})
    resultCode = header.get('resultCode', 'No Code Found')
    resultMsg = header.get('resultMsg', 'No Message Found')

    return data, resultCode, resultMsg

# 2. Body의 items 배열에서 fcstTime에 일치하는 TMP(기온), REH(습도), PCP(강수량), PTY(강수형태) 추출
def extract_weather_data(data, baseDate, baseTime, operationDate, operationTime):
    items = data.get('response', {}).get('body', {}).get('items', {}).get('item', [])

    # 최저기온 관련 정보
    TMN_value = None
    TMN_time = None
    REH_at_TMN = None
    PCP_at_TMN = None

    # operationDate를 datetime 형식으로 변환
    operation_date_dt = datetime.strptime(operationDate, "%Y%m%d")

    # TMN 값 추출
    tmn_item = next((item for item in items if item['fcstDate'] == operationDate and item['category'] == 'TMN'), None)
    if tmn_item:
        TMN_value = float(tmn_item['fcstValue'])
        TMN_time = tmn_item['fcstTime']
        REH_at_TMN = next((item['fcstValue'] for item in items if item['fcstDate'] == operationDate and item['fcstTime'] == TMN_time and item['category'] == 'REH'), None)
        PCP_at_TMN = next((item['fcstValue'] for item in items if item['fcstDate'] == operationDate and item['fcstTime'] == TMN_time and item['category'] == 'PCP'), None)

        try:
            REH_at_TMN = int(REH_at_TMN)
        except (ValueError, TypeError):
            REH_at_TMN = None

    # 시간별 예보 데이터 정리
    time_dict = {}
    for item in items:
        fcst_date = item['fcstDate']
        fcst_time = item['fcstTime']
        category = item['category']

#        if fcst_date != operationDate:
#            continue

        if fcst_time not in time_dict:
            time_dict[fcst_time] = {}

        time_dict[fcst_time][category] = item['fcstValue']

    # 결과 리스트 생성
    result_list = []
    for fcst_time, values in time_dict.items():
        # TMP, REH 안전하게 변환
        try:
            TMP_value = float(values.get('TMP')) if values.get('TMP') not in [None, ''] else None
        except (ValueError, TypeError):
            TMP_value = None

        try:
            REH_value = int(values.get('REH')) if values.get('REH') not in [None, ''] else None
        except (ValueError, TypeError):
            REH_value = None

        result_list.append({
            'start_date': operationDate,
            'start_time': fcst_time,
            'baseDate': baseDate,
            'baseTime': baseTime,
            'TMP_value': TMP_value,
            'REH_value': REH_value,
            'PCP_value': values.get('PCP'),
            'PTY_value': values.get('PTY'),
            'TMN_value': TMN_value,
            'REH_TMN_value': REH_at_TMN,  # TMN 시간 기준의 습도
        })
    return result_list

def get_dew_point_c(TMN, REH):
    A = 17.27
    B = 237.7
    alpha = ((A * TMN) / (B + TMN)) + math.log(REH / 100.0)
    return (B * alpha) / (A - alpha)

def check_device_monitoring_mode(mode, TMN, REH, PCP, ground_temp, dew_point):
    """
    감시 모드에 따라 온도 조건을 체크하는 함수.
    
    Parameters:
    mode (str): 감시 모드 ('01' - 일반감시, '02' - 강한감시)
    TMN : 기온
    REH : 습도
    PCP : 강수량
    ground_temp : 지면 온도
    dew_point : 이슬점 온도

    Returns:
    int: 조건에 부합할 경우 1을 반환, 그렇지 않으면 0을 반환
    """
    
    # 일반감시 모드 ('01')
    if mode == '01':
        if dew_point > ground_temp and TMN < 4.0:
            return 1
        elif PCP != '강수없음' and TMN < 4.0:  # 수정된 비교 연산자
            return 1

    # 강한감시 모드 ('02')
    elif mode == '02':
        if dew_point > ground_temp and TMN < 5.0:
            return 1
        elif PCP != '강수없음' and TMN < 5.0:  # 수정된 비교 연산자
            return 1

    return 0


def check_snow_monitoring_mode(PTY):
    """
    강설 모드 관련 조건을 체크하는 함수.
    - 강수 형태가 비(PTY == 1)이고 기온이 4도 미만일 때
    """
    # 강수 형태가 눈(PTY == 2, 3, 6, 7)일 때
    if PTY in ['0', '2', '3', '6', '7']:
        return 1
    return 0  # 조건에 맞지 않으면 0 반환

def check_rain_monitoring_mode(PTY, TMN):
    """
    강수 모드 관련 조건을 체크하는 함수.
    - 강수 형태가 비(PTY == 1, 5)이고 기온이 4도 미만일 때
    """
    if PTY in ['1', '5'] and TMN < 4:
        return 1
    
    return 0  # 조건에 맞지 않으면 0 반환

def generate_operation_history(weather_data, mac_address, ground_temp, weather_mode):
    try:
        # 순서대로 시간과 날짜를 기준으로 정렬
        weather_data.sort(key=lambda x: (x['start_date'], x['start_time']))
        logger.info(f"weather_data 정렬 완료 for MAC: {mac_address}")

        sq_counter = 1

        try:
            latest_history = OperationHistory.objects.filter(mac_address=mac_address).latest('id')
            latest_end_time = datetime.strptime(f"{latest_history.end_date} {latest_history.end_time}", "%Y%m%d %H%M")
        except OperationHistory.DoesNotExist:
            latest_end_time = datetime.min
            logger.info(f"OperationHistory가 존재하지 않아 기본값으로 설정되었습니다 for MAC: {mac_address}")

        for weather in weather_data:
            try:
                start_date = weather['start_date']
                start_time = weather['start_time']
                PTY_value = weather['PTY_value']
                TMN_value = weather.get('TMN_value')
                REH_value = weather.get('REH_value')
                PCP_value = weather.get('PCP_value')
                TMP_value = weather.get('TMP_value')

                snow_mode = check_snow_monitoring_mode(PTY_value)
                rain_mode = check_rain_monitoring_mode(PTY_value, TMN_value)

                if TMN_value is None or REH_value is None or PCP_value is None or ground_temp is None:
                    monitoring_mode = 0
                else:
                    monitoring_mode = check_device_monitoring_mode(
                        weather_mode, TMN_value, REH_value, PCP_value, ground_temp,
                        get_dew_point_c(TMN_value, REH_value)
                    )

                logger.info(f"[{start_date} {start_time}] PTY_value: {PTY_value}, snow_mode: {snow_mode}, rain_mode: {rain_mode}, monitoring_mode: {monitoring_mode}")

                # 눈/비 감지 모드
                if snow_mode == 1 or rain_mode == 1:
                    weather_mode = '04' if snow_mode == 1 else '03'

                    end_date_dt = datetime.strptime(start_date, "%Y%m%d") + timedelta(days=1)
                    end_date = end_date_dt.strftime("%Y%m%d")
                    end_time = start_time

                    # ✅ update_or_create 사용
                    obj, created = OperationHistory.objects.update_or_create(
                        mac_address=mac_address,
                        start_date=start_date,
                        start_time=start_time,
                        defaults={
                            'sq': sq_counter,
                            'end_date': end_date,
                            'end_time': end_time,
                            'weather_mode': weather_mode,
                            'pty': PTY_value,
                            'tmn': TMN_value,
                            'TMP': TMP_value,
                            'reh': REH_value,
                            'pcp': PCP_value,
                            'ground_temp': ground_temp
                        }
                    )
                    logger.info(f"OperationHistory {'생성' if created else '업데이트'} 완료 for MAC: {mac_address}, SQ: {sq_counter}")
                    sq_counter += 1

                # 감시 모드 0000 기준
                elif monitoring_mode == 1 and start_time == '0000':
                    end_date = start_date
                    end_time = '0800'
                    current_end_time = datetime.strptime(f"{end_date} {end_time}", "%Y%m%d %H%M")

                    if current_end_time > latest_end_time:
                        # ✅ update_or_create 사용
                        obj, created = OperationHistory.objects.update_or_create(
                            mac_address=mac_address,
                            start_date=start_date,
                            start_time=start_time,
                            defaults={
                                'sq': sq_counter,
                                'end_date': end_date,
                                'end_time': end_time,
                                'weather_mode': weather_mode,
                                'pty': PTY_value,
                                'tmn': TMN_value,
                                'TMP': TMP_value,
                                'reh': REH_value,
                                'pcp': PCP_value,
                                'ground_temp': ground_temp
                            }
                        )
                        logger.info(f"OperationHistory {'생성' if created else '업데이트'} 완료 for MAC: {mac_address}, SQ: {sq_counter}")
                        sq_counter += 1

            except Exception as e:
                logger.error(f"OperationHistory 생성 중 오류 발생 for MAC: {mac_address}, SQ: {sq_counter}: {e}", exc_info=True)

    except Exception as e:
        logger.error(f"generate_operation_history 실행 중 오류 발생 for MAC: {mac_address}: {e}", exc_info=True)


# 현재 기기 상태를 조회 : 대시보드에서 사용
def get_device_operation_history(mac_address):
    try:
        # Step 1: Device 모델에서 mac_address로 탐색
        device = Device.objects.get(mac_address=mac_address)

        # Step 2: Device에서 start_date, start_time 값을 가져옴
        start_date = device.start_date
        start_time = device.start_time

        # Step 3: OperationHistory 모델에서 start_date, start_time, mac_address로 필터링
        operation_history = OperationHistory.objects.filter(
            mac_address=mac_address,
            start_date=start_date,
            start_time=start_time
        ).first()  # 여러건 있을 시 첫 번째 값만 가져옴

        # Step 4: 결과를 리턴 (Device와 OperationHistory)
        return {
            'device': device,
            'operation_history': operation_history,
        }

    except Device.DoesNotExist:
        return {'error': 'Device not found'}
    except Exception as e:
        return {'error': str(e)}


def get_filtered_operation_history(mac_address, date):
    """
    입력받은 mac_address와 일자(YYYYMMDD)를 기준으로 OperationHistory 객체를 필터링하고,
    start_date와 start_time 기준으로 정렬한 결과를 반환.
    
    Parameters:
    mac_address (str): MAC 주소
    date (str): 필터링할 일자 ('YYYYMMDD')
    
    Returns:
    QuerySet: 필터링된 OperationHistory 객체들의 QuerySet
    """
    # OperationHistory 모델에서 mac_address와 일자로 필터링
    filtered_history = OperationHistory.objects.filter(
        mac_address=mac_address,
        end_date=date
    ).order_by('start_date', 'start_time')  # 과거 일자가 위, 미래 일자가 아래로 정렬

    print(filtered_history)
    return filtered_history
