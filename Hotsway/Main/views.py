from django.shortcuts import render, get_object_or_404, redirect
import re
from django.db import transaction
from django.apps import apps
from django.shortcuts import render, get_object_or_404
from django.shortcuts import render, redirect
from django.contrib.auth.decorators import login_required
# Device 모델은 Accounts App에 정의되어 있으므로, Main App에서 사용할 수 있도록 import 합니다.
from Accounts.models import Device
# Django의 CSRF 토큰 검사를 비활성화하기 위해 csrf_exempt 데코레이터를 import합니다.
from django.views.decorators.csrf import csrf_exempt
# Django의 timezone 모듈을 import하여 시간과 관련된 작업을 할 수 있도록 합니다.
from django.utils import timezone
# Django의 HttpResponse 및 JsonResponse를 import합니다.
from django.http import HttpResponse, JsonResponse
# JSON 데이터를 파싱하기 위해 json 모듈을 import합니다.
import json
# HTTP 요청을 위해 requests 모듈을 import합니다.
import requests
from django.contrib import messages
# logging 을 위해 logging 모듈을 import 합니다.
import logging
import paho.mqtt.client as mqtt
from django.conf import settings  # Django 설정 가져오기
from Main.hotsway_main_function import get_device_operation_history, get_filtered_operation_history
from datetime import datetime

# 로거 인스턴스를 가져옵니다.
logger = logging.getLogger('Main')
# 디버그 메시지를 로그에 기록합니다.
# sample log
# logger.debug('This is a debug message')
# logger.info('This is an info message')
# logger.warning('This is a warning message')
# logger.error('This is an error message')
# logger.critical('This is a critical message')

# MQTT 브로커 정보(settings.py를 통해 중앙에서 관리)
MQTT_BROKER = settings.MQTT_BROKER  # EC2 인스턴스의 공인 IP 주소
MQTT_PORT = settings.MQTT_PORT      # Mosquitto의 기본 포트

# MQTT 클라이언트 초기화
mqtt_client = mqtt.Client()

# Create your views here.


# 공통함수[1] : username 기준 보유 device 조회
def get_user_device(request):
    # 로그인한 사용자 계정에 등록된 기기 리스트를 가져옵니다.
    devices = apps.get_model('Accounts','Device').objects.filter(username=request.user.username)
    return render(request, '???.html', {'devices': devices})

# 공통함수[2] : username 기준 보유 device 조회
def deviceInfo(request):
    mac_address = request.POST.get('mac_address')
    device = apps.get_model('Accounts','Device').objects.get(mac_address=mac_address, username=request.user.username)
    return render(request, '???.html', {'device': device})

##############################################
################ DahBoard 메뉴 ################
# 기능 : DASHBOARD 메뉴 선택 화면
# DASHBOARD 메인 메뉴
@login_required
@login_required
@login_required
@login_required
@login_required
@login_required
def device_dash(request):
    action = request.GET.get('action', None)
    
     # 메인 메뉴에서 대시보드 클릭 시 내 보유기기 조회 (manage_device_list)
    if action == 'inq':

        # types :  화면의 제목에 표시됨
        # redirect_url : 보유기기 클릭 시 이동 화면 정의
        types = '현재 상태'
        redirect_url = '/main/device_dash/'
        devices = apps.get_model('Accounts','Device').objects.filter(username=request.user.username)
    
        return render(request, 'manage_device_list.html', {
            'types': types,
            'redirect_url': redirect_url,
            'devices': devices
        })

    # 내 보유기기 클릭 시 실제 작업을 수행하는 화면으로 이동 (device_dash) 

    else:
        mac_address = request.GET.get('mac_address')
        try:
            result = get_device_operation_history(mac_address)

            device = result['device']
            operation_history = result['operation_history']

            # registered_at과 현재 시간 비교
            if device and device.registered_at:
                now = datetime.now()
                registered_at = device.registered_at  # registered_at 필드
                days_difference = (now - registered_at).days+1  # 일수 차이 계산
            else:
                days_difference = None  # device가 없거나 registered_at이 없는 경우


            # start_date 값을 변환
            if operation_history and operation_history.start_date:
                start_date_value = str(operation_history.start_date)  # start_date를 문자열로 변환
                formatted_start_date = f"{start_date_value[:4]}/{start_date_value[4:6]}/{start_date_value[6:]}"  # '2024/08/02' 형태로 변환
                operation_history.start_date = formatted_start_date  # 변환된 값을 다시 할당

            # end_date 값을 변환
            if operation_history and operation_history.end_date:  # end_date가 존재하는 경우
                end_date_value = str(operation_history.end_date)  # end_date를 문자열로 변환
                formatted_end_date = f"{end_date_value[:4]}/{end_date_value[4:6]}/{end_date_value[6:]}"  # '2024/08/02' 형태로 변환
                operation_history.end_date = formatted_end_date  # 변환된 값을 다시 할당   

            # 결과를 템플릿에 전달
            return render(request, 'device_dash.html', { 
                'device': device,
                'operation_history': operation_history,
                'days_difference': days_difference  # 결과로 추가
            })
        except Device.DoesNotExist:
            messages.error(request, '해당 기기가 존재하지 않습니다.')
            return redirect('device_dash')

########################################################
######## DASH BOARD LEVEL 1 기기 세부 조회 ###############        
def device_dash_detail(request):
    action = request.GET.get('action', None)
    
    if action == 'inq':
        # 디바이스 수정 대상건 조회 URL로 리디렉트
        types = '이력 조회'
        redirect_url = '/main/device_dash_detail/'
        devices = apps.get_model('Accounts','Device').objects.filter(username=request.user.username)

        return render(request, 'manage_device_list.html', {
            'types': types,
            'redirect_url': redirect_url,
            'devices': devices
        })
 
    else:
        if request.method == 'POST':
            # POST 요청으로 날짜를 받아서 데이터를 조회합니다.
            mac_address = request.POST.get('mac_address')
            device_name = request.POST.get('device_name')
            date = request.POST.get('date')

            # date 값을 yyyy-mm-dd 형식에서 datetime 객체로 변환
            if date:  # date 값이 존재할 경우
                # datetime 객체로 변환
                date_obj = datetime.strptime(date, '%Y-%m-%d')

                # yyyymmdd 형식으로 변환
                formatted_date = date_obj.strftime('%Y%m%d')

            try:
                filtered_history = get_filtered_operation_history(mac_address, formatted_date)

                if 'filtered_history' in filtered_history:
                    filtered_history = filtered_history['filtered_history']

                # 결과를 템플릿에 전달
                return render(request, 'device_dash_detail.html', { 
                    'operation_historys': filtered_history,
                    'date' : date,
                    'mac_address' : mac_address,
                    'device_name' : device_name
                })

            except Exception as e:
                messages.error(request, '데이터 조회 중 오류가 발생했습니다.')
                return redirect('device_dash_detail')

        elif request.method == 'GET':
            # GET 요청으로 오늘 날짜를 받아서 데이터를 조회합니다.
            # GET 요청으로 MAC 주소를 받아 기기 상제정보를 조회 합니다.

            mac_address = request.GET.get('mac_address')
            device = apps.get_model('Accounts','Device').objects.get(mac_address=mac_address, username=request.user.username)

            now = datetime.now()

            formatted_date = now.strftime('%Y%m%d')

             # input form 때문에 수정
            date = now.strftime('%Y-%m-%d') 
            mac_address = request.GET.get('mac_address')

            try:
                filtered_history = get_filtered_operation_history(mac_address, formatted_date)

                if 'filtered_history' in filtered_history:
                    filtered_history = filtered_history['filtered_history']

                # 결과를 템플릿에 전달
                return render(request, 'device_dash_detail.html', { 
                    'operation_historys': filtered_history,
                    'date' : date,
                    'mac_address': mac_address,
                    'device_name' : device.device_name
                })

            except Device.DoesNotExist:
                messages.error(request, '해당 기기가 존재하지 않습니다.')
                return redirect('device_dash_detail')

# 회원정보 관리
def modify_user_info(request):
    return render(request, 'modify_user_info.html')

##############################################
################ 기기관리 #####################


################################################################
# 기능 : 기기관리 기능 조회 매뉴 ( 등록, 수정, 삭제, 조회)
# 세부설명 : 기기관리 작업을 수행하기 위한 메뉴 선택 화면
#################################################################

def manage_device_main(request):
    return render(request, 'manage_device_main.html')


################################################################
# 기능 : 기기관리 작업결과 조회
# 세부설명 : 기기관리 작업 수행 후 결과를 조회하는 화면
#################################################################

def manage_device_result(request):
    return render(request, 'manage_device_result.html')

################################################################
# 기능 : 기기관리 등록
# 세부설명 : 보유 기기를 등록 할 수 있는 화면
#################################################################

def manage_device_register(request):
    # POST 요청일 때 폼 렌더링
    if request.method == 'POST':
        # 폼에서 제출된 데이터 가져오기
        # mac_address = request.POST['mac_address']
        # device_name = request.POST['device_name']
        # weather_mode = request.POST['weather_mode']

        mac_address = request.POST.get('mac_address')
        device_name = request.POST.get('device_name')
        weather_mode = request.POST.get('weather_mode', '00')  # 기본값 설정        

        # 현재 로그인한 사용자 가져오기
        username = request.user.username

        try:
            # mac_address와 username으로 Device 객체를 조회
            device = apps.get_model('Accounts','Device').objects.get(mac_address=mac_address)
            # 이미 등록된 기기인 경우, 사용자에게 알림 메시지를 반환
            return render(request, 'manage_device_result.html', {'error': '이미 등록된 기기입니다.', 'user': request.user, 'device': device})
            
        except Device.DoesNotExist:
            # Device 모델에 데이터 저장
            device = apps.get_model('Accounts','Device').objects.create(
                mac_address=mac_address,
                username=username,
                device_name=device_name,
                weather_mode=weather_mode
            )
            # 성공 메시지를 포함하여 다시 렌더링
            return render(request, 'manage_device_result.html', {'message': 'Device 등록 완료', 'user': request.user,'device': device})

    
    # GET 요청일 때 폼 렌더링
    return render(request, 'manage_device_register.html', {'user': request.user})


################################################################
# 기능 : 기기관리 수정
# 세부설명 : 보유 기기를 수정 할 수 있는 화면
#################################################################

@login_required
def manage_device_modify(request):
    """기기 수정:
    - 관리자: username 선택 → 기기 목록 → 개별 수정
    - 일반: 본인 기기만
    템플릿: templates/accounts/device_modify.html
    """
    Device = apps.get_model('Accounts', 'Device')
    is_admin = request.user.is_superuser or request.user.is_staff

    # 선택 계정 결정
    selected_username = request.GET.get('username') if is_admin else request.user.username
    if selected_username:
        selected_username = selected_username.strip()

    # 편집 대상 MAC
    mac_q = (request.GET.get('mac_address') or '').strip()

    errors, form = {}, {}

    # POST 저장 로직
    if request.method == 'POST':
        selected_username = request.POST.get('username') or (request.user.username)
        selected_username = selected_username.strip()

        mac_original = (request.POST.get('mac_original') or '').strip()
        mac_address  = (request.POST.get('mac_address') or '').strip()
        device_name  = (request.POST.get('device_name') or '').strip()
        status = None  # ignored (display-only)

        form = {'mac_address': mac_address, 'device_name': device_name, 'status': status}

        # 권한 체크: 일반 사용자면 본인만
        if not is_admin and selected_username.lower() != request.user.username.lower():
            messages.error(request, '권한이 없습니다.')
            return redirect('/main/manage_device_modify/')

        # 필드 검증
        if not device_name:
            errors['device_name'] = '모델(기기 이름)을 입력하세요.'
        if not mac_address:
            errors['mac_address'] = 'MAC 주소를 입력하세요.'
        elif not re.match(r'^([0-9A-Fa-f]{2}:){5}[0-9A-Fa-f]{2}$', mac_address):
            errors['mac_address'] = 'MAC 형식이 올바르지 않습니다. 예) AA:BB:CC:DD:EE:FF'

        if False and status not in ():  # status locked
            errors['status'] = '상태는 ACTIVE/INACTIVE/ERROR 중 하나여야 합니다.'

        # 대상 로드
        try:
            obj = Device.objects.get(username__iexact=selected_username, mac_address=mac_original)
        except Device.DoesNotExist:
            errors['mac_address'] = '대상 기기를 찾을 수 없습니다.'

        # MAC 중복 체크(변경 시)
        if not errors and mac_original != mac_address:
            if Device.objects.filter(mac_address__iexact=mac_address).exists():
                errors['mac_address'] = '해당 MAC 주소가 이미 존재합니다.'

        if errors:
            return render(request, 'accounts/device_modify.html', {
                'users': User.objects.filter(is_active=True, is_staff=False, is_superuser=False).order_by('username') if is_admin else [],
                'selected_username': selected_username,
                'devices': Device.objects.filter(username__iexact=selected_username).order_by('device_name','mac_address'),
                'device': obj if 'obj' in locals() else None,
                'errors': errors,
                'form': form,
        'status_list': ['ACTIVE','INACTIVE','ERROR'],
            })

        # 저장
        obj.device_name = device_name
    # obj.status = status  # display-only (locked)
        if mac_address != mac_original:
            obj.mac_address = mac_address
        obj.save()

        messages.success(request, '기기 정보가 저장되었습니다.')
        # 편집 완료 후 목록으로
        url = '/main/manage_device_modify/'
        if is_admin:
            url += f'?username={selected_username}'
        return redirect(url)

    # GET 화면 로딩
    users_qs = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).order_by('username') if is_admin else []
    devices_qs = Device.objects.filter(username__iexact=selected_username).order_by('device_name','mac_address') if selected_username else []

    device_obj = None
    if mac_q:
        try:
            device_obj = Device.objects.get(username__iexact=selected_username, mac_address=mac_q)
        except Device.DoesNotExist:
            messages.error(request, '편집할 기기를 찾을 수 없습니다.')

    return render(request, 'accounts/device_modify.html', {
        'users': users_qs,
        'selected_username': selected_username,
        'devices': devices_qs,
        'device': device_obj,
        'errors': errors,
        'form': form,
        'status_list': ['ON','OFF','INACTIVE'],
    })
def manage_device_delete(request):
    """
    메인 메뉴의 '기기 삭제' 화면.
    - GET: (?action=inq)&?username=... → 계정 선택/목록 표시
    - POST: 체크된 mac_address들 삭제 (username 유지)
    템플릿: accounts/device_delete.html  (users, selected_username, devices 사용)
    """
    User = get_user_model()
    Device = apps.get_model('Accounts', 'Device')

    is_admin = request.user.is_staff or request.user.is_superuser
    action = (request.GET.get('action') or '').strip()

    # 선택된 계정 (admin은 드롭다운으로 선택, 일반사용자는 본인 고정)
    selected_username = (request.GET.get('username') or request.POST.get('username') or '').strip()
    if not is_admin:
        selected_username = request.user.username

    # 드롭다운 사용자 목록 (관리자만)
    users = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).order_by('username') if is_admin else []

    # 현재 선택 계정의 기기 목록
    devices = Device.objects.none()
    if selected_username:
        devices = Device.objects.filter(username__iexact=selected_username).order_by('device_name', 'mac_address')

    if request.method == 'POST':
        # 체크박스 여러 개
        mac_list = request.POST.getlist('mac_address')
        if not selected_username:
            messages.error(request, '계정을 선택하세요.')
        elif not mac_list:
            messages.error(request, '삭제할 기기를 선택하세요.')
        else:
            from django.db import transaction
            with transaction.atomic():
                deleted_count, _ = Device.objects.filter(
                    username__iexact=selected_username,
                    mac_address__in=mac_list
                ).delete()
            messages.success(request, f"{selected_username}의 기기 {deleted_count}대가 삭제되었습니다.")
        # PRG 패턴: 같은 페이지로 돌아가되 username 유지
        return redirect(f"{request.path}?action=inq&username={selected_username}")

    # GET 렌더 (action 유무와 상관없이 템플릿 사용)
    return render(request, "accounts/device_delete.html", {
        "types": "삭제",
        "redirect_url": request.path,
        "users": users,
        "selected_username": selected_username,
        "devices": devices,
    })

def manage_device_list(request):
    devices = apps.get_model('Accounts','Device').objects.filter(username=request.user)
    context = {
        'types': '상세조회',
        'devices': devices,
        'redirect_url' : '/main/manage_device_detail/'
    }
    return render(request, 'manage_device_list.html', context)


def manage_device_detail(request):

    action = request.GET.get('action', None)
    
    if action == 'inq':
        # '삭제 기기'라는 타입과 리디렉션 URL을 템플릿에 전달
        types = '상세조회'
        redirect_url = '/main/manage_device_detail/'
        devices = apps.get_model('Accounts','Device').objects.filter(username=request.user.username)

        return render(request, 'manage_device_list.html', { 
            'types': types,
            'redirect_url': redirect_url,
            'devices': devices
        })

    else:

        # GET 요청으로 MAC 주소를 받아 기기 상제정보를 조회 합니다.
        redirect_url = '/main/manage_device_detail/'

        mac_address = request.GET.get('mac_address')
        device = apps.get_model('Accounts','Device').objects.get(mac_address=mac_address, username=request.user.username)

        return render(request, 'manage_device_detail.html', { 
            'redirect_url': redirect_url,
            'device': device
        })


def about(request):
    return render(request, 'about.html')



######################################
######## (실시간) 사용자 제어  ########
def control_device_realtime(request):
    # 로그인한 사용자 계정에 등록된 기기 리스트를 가져옵니다.
    devices = apps.get_model('Accounts','Device').objects.filter(username=request.user.username)
    return render(request, 'control_device_realtime.html', {'devices': devices})


######################################
######## ESP32 <> Server 통신 ########
# 제작자 : 고한새
# 기능 : Server -> ESP32 명령 - Device On/Off 등
# 기기를 제어하는 공통 함수
def control_device(mac_address, action):
    logger.debug('control_device 진입')  # 로그 출력
    
    try:
        # mac_address로 Device 객체를 조회합니다.
        device = apps.get_model('Accounts','Device').objects.get(mac_address=mac_address)
        logger.debug('device : %s', device)  # 로그 출력        
    except Device.DoesNotExist:
        logger.debug('DoesNotExist')  # 로그 출력  
        return {'error': 'Device not found'}

    # MQTT 클라이언트를 서버에 연결합니다.
    try:
        logger.debug('MQTT 클라이언트 연결 시도')  # 로그 출력
        mqtt_client.connect(MQTT_BROKER, MQTT_PORT, 60)
        mqtt_client.loop_start()  # MQTT 클라이언트를 시작합니다.
        
        # 제어 명령을 전달하기 위한 데이터를 구성합니다.
        control_data = {
            'status': action
        }
        control_topic = f"devices/{device.mac_address}/control"  # MQTT 토픽을 구성합니다.
        logger.debug('control_topic : %s', control_topic)  # 로그 출력

        logger.debug('MQTT 메시지 발행 전')  # 로그 출력
        # MQTT 메시지를 발행합니다.
        mqtt_client.publish(control_topic, str(control_data))
        logger.debug('MQTT 메시지 발행 후')  # 로그 출력
        
        mqtt_client.loop_stop()  # MQTT 클라이언트를 정지합니다.
        mqtt_client.disconnect()  # MQTT 클라이언트를 종료합니다.

        if action == 'OFF':
            # Device 정보 업데이트
            device.start_date = None
            device.start_time = None
            device.end_date   = None
            device.end_time   = None
            device.device_working_reason = '00'

            device.save()
            logger.info(f"Device {device.mac_address} 업데이트 완료")

        logger.info('요청 성공')  # 로그 출력
        #return {'요청 성공'}        
        return {'message': '요청 성공'}
    except Exception as e:
        logger.debug('MQTT 오류: %s', e)  # 로그 출력
        return {'error': str(e)}

# CSRF 검사를 비활성화하는 데코레이터를 적용하여 이 뷰를 정의합니다.
#@csrf_exempt
def control_device_view(request):
    logger.debug('control_device_view 진입') # log

    # 요청 메서드가 POST인지 확인합니다.
    if request.method == 'POST':
        # 요청의 본문을 JSON 형식으로 파싱합니다.
        data = json.loads(request.body)
        # JSON 데이터에서 mac_address와 action 값을 가져옵니다.
        mac_address = data.get('mac_address')
        action = data.get('action')

        logger.info('mac_address : %s', mac_address) # log
        logger.info('action : %s', action) # log

        # 공통 제어 함수(control_device)를 호출하여 결과를 가져옵니다.
        result = control_device(mac_address, action)

        # 결과를 JSON 응답으로 반환합니다.
        return JsonResponse(result, status=200 if 'message' in result else 400)
    # 요청 메서드가 POST가 아닌 경우, 오류 응답을 반환합니다.
    return JsonResponse({'error': 'Invalid request'}, status=400)


# ==== 홈 진입 컨트롤러 ====
from django.contrib.auth.views import LoginView
from django.contrib.auth import get_user_model
User = get_user_model()
try:
    from Devices.models import Device
except Exception:
    Device = None

def home(request):
    """
    / 로 들어올 때 동작:
    - 비로그인: 로그인 화면 렌더
    - 관리자: 관리자 홈 템플릿
    - 일반 사용자: 내 기기 목록 템플릿
    """
    if not request.user.is_authenticated:
        # 리다이렉트가 아니라 '로그인 템플릿'을 그대로 렌더
        return LoginView.as_view(template_name='registration/login.html')(request)

    if request.user.is_staff or request.user.is_superuser:
        return render(request, "main/admin_home.html", {"user": request.user})

    # 일반 사용자: 내 기기 목록
    devices = apps.get_model('Accounts','Device').objects.filter(username=request.user.username).order_by("device_name")
    return render(request, "main/user_devices.html", {
        "user": request.user,
        "devices": devices,
    })

@login_required

@login_required
def dashboard(request):
    # 관리자 여부
    is_admin = request.user.is_superuser or request.user.is_staff

    # 조회 대상 사용자: 기본은 본인
    target_user = request.user

    # 관리자는 ?user=<username>으로 대상 전환
    if is_admin:
        q = (request.GET.get('user') or '').strip()
        if q:
            target_user = get_object_or_404(User, username=q)

    # Device 모델 로드
    Device = apps.get_model('Accounts', 'Device')

    # 선택 사용자 기준으로 기기 조회 (대소문자 무시)
    devices = list(
        Device.objects
        .filter(username__iexact=target_user.username)
        .order_by('device_name', 'mac_address')
    )

    # 관리자만 전체 사용자 드롭다운 제공
    users_for_select = (
        User.objects.filter(is_active=True, is_staff=False, is_superuser=False)
        .only('username')
        .order_by('username')
        if is_admin else []
    )

    # 실제 사용하는 템플릿은 프로젝트 구조상 'dashboard.html'
    return render(request, 'dashboard.html', {
        'is_admin': is_admin,
        'users_for_select': users_for_select,
        'target_user': target_user,
        'devices': devices,
    })

from django.contrib.auth.decorators import login_required
from django.shortcuts import render, get_object_or_404
from django.contrib.auth import get_user_model
from django.apps import apps

User = get_user_model()

@login_required
def device_detail_user(request, mac):
    """
    일반 사용자: 자신의 기기만 볼 수 있음
    관리자: ?user=<username> 으로 대상 전환 가능
    템플릿: Main/templates/device_detail_user.html
    """
    Device = apps.get_model('Accounts', 'Device')

    is_admin = request.user.is_superuser or request.user.is_staff
    target_user = request.user
    if is_admin:
        q = (request.GET.get('user') or '').strip()
        if q:
            target_user = get_object_or_404(User, username=q)

    obj = get_object_or_404(Device, mac_address=mac, username=target_user.username)

    ctx = {
        "is_admin": is_admin,
        "target_user": target_user,
        "device": obj,
        "status": getattr(obj, "status", None),
        "ground_temp": getattr(obj, "ground_temp", None),
        "last_checked": getattr(obj, "last_checked", None),
        "latitude": getattr(obj, "latitude", None),
        "longitude": getattr(obj, "longitude", None),
        "nx": getattr(obj, "nx", None),
        "ny": getattr(obj, "ny", None),
        "weather_mode": getattr(obj, "weather_mode", None),
        "start_date": getattr(obj, "start_date", None),
        "start_time": getattr(obj, "start_time", None),
        "end_date": getattr(obj, "end_date", None),
        "end_time": getattr(obj, "end_time", None),
        "air_temp": getattr(obj, "air_temp", None),
        "dew_point": getattr(obj, "dew_point", None),
    }
    return render(request, "device_detail_user.html", ctx)
