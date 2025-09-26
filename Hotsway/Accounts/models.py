# Accounts/models.py
from django.contrib.auth.models import AbstractUser
from django.db import models
from django.utils import timezone

class CustomUser(AbstractUser):
    """
    CustomUser 모델은 Django의 기본 User 모델을 확장하여 추가 필드를 포함합니다.
    username 필드는 Primary Key로 설정되며, 중복을 허용하지 않습니다.
    email 필드는 중복을 허용하지 않습니다.
    """
    
    # username 필드는 기본적으로 고유해야 합니다. 여기서는 Primary Key로 사용합니다.
    username = models.CharField(max_length=150, unique=True, primary_key=True)
    
    # email 필드는 중복을 허용하지 않습니다.
    email = models.EmailField(unique=True)
    
    # 회사명 필드 (기본값으로 'Unknown Company' 설정)
    company_name = models.CharField(max_length=255, default='Unknown Company')
    
    # 주소 필드 (기본값으로 'Unknown Address' 설정)
    address = models.CharField(max_length=255, default='Unknown Address')
    
    # 유선전화번호 필드 (기본값으로 '000-000-0000' 설정)
    office_phone = models.CharField(max_length=20, default='000-000-0000')
    
    # 핸드폰번호 필드 (기본값으로 '000-000-0000' 설정)
    mobile_number = models.CharField(max_length=20, default='000-000-0000')
    
    def get_username(self):
        """
        사용자를 식별하는 데 사용될 필드를 반환합니다.
        기본적으로 username 필드를 사용합니다.

        get_username() 메서드 오버라이드: 
        Django의 인증 시스템은 기본적으로 사용자를 식별하는 데 username 필드를 사용합니다. 
        따라서 CustomUser 모델에서 get_username() 메서드를 오버라이드하여 사용자를 식별하는 방법을 변경할 수 있습니다.
        """
        return self.username
    
    def __str__(self):
        """
        이 메서드는 CustomUser 객체를 문자열로 표현할 때 사용됩니다.
        기본적으로 사용자 이름을 반환합니다.
        """
        return self.username


class Device(models.Model):
    # MAC Address 필드 (유일한 값, Primary Key로 설정)
    mac_address = models.CharField(max_length=17, primary_key=True)
    
    # CustomUser의 username을 저장하는 필드
    username = models.CharField(max_length=150)
    
    # 기기 이름 필드
    device_name = models.CharField(max_length=255)
    
    # 위도 필드
    latitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True) 
    
    # 경도 필드
    longitude = models.DecimalField(max_digits=9, decimal_places=6, null=True, blank=True)

    # nx 필드(data.go.kr X좌표)
    nx = models.IntegerField(default=0, null=True, blank=True)   
    
    # ny 필드(data.go.kr Y좌표)
    ny = models.IntegerField(default=0, null=True, blank=True)
    
    # 날씨 감지 모드 필드 (미사용 : '00', 약한감시 : '01', 강한감시 : '02', 사용자조작 : '05')
    weather_mode = models.CharField(max_length=2, default='00')

    # 시작일자 (YYYYMMDD 형식)
    start_date = models.CharField(max_length=8, null=True, blank=True)

    # 시작시간 (HHMM 형식) 
    start_time = models.CharField(max_length=4, null=True, blank=True)

    # 종료일자 (YYYYMMDD 형식)
    end_date = models.CharField(max_length=8, null=True, blank=True)

    # 종료시간 (HHMM 형식)
    end_time = models.CharField(max_length=4, null=True, blank=True)
    
    # 동작 이유 필드
    device_working_reason = models.CharField(max_length=2, default='00', null=True, blank=True)

    # 지면 온도 필드 (추가된 부분)
    ground_temp = models.FloatField(default=0.0)

    # 마지막 체크 시간 필드 (자동으로 현재 시간으로 업데이트)
    last_checked = models.DateTimeField(auto_now=True)
    
    # 상태 필드 (기본값 'OFF')
    status = models.CharField(max_length=10, default='OFF')

    # 디바이스 등록 일자
    registered_at = models.DateTimeField(auto_now_add=True)
    
    def __str__(self):
        return self.mac_address
    
class OperationHistory(models.Model):

    # 기본 키 추가(복합KEY를 사용하므로 명시적으로 추가)
    id = models.BigAutoField(primary_key=True)

    # MAC 주소 (예: '00:1A:2B:3C:4D:5E')
    mac_address = models.CharField(max_length=17)

    # 순번 (INT)
    sq = models.IntegerField()

    # 시작일자 (YYYYMMDD 형식)
    start_date = models.CharField(max_length=8, null=True, blank=True)

    # 시작시간 (HHMM 형식) 
    start_time = models.CharField(max_length=4, null=True, blank=True)

    # 종료일자 (YYYYMMDD 형식)
    end_date = models.CharField(max_length=8, null=True, blank=True)

    # 종료시간 (HHMM 형식)
    end_time = models.CharField(max_length=4, null=True, blank=True)

    # 날씨 모드
    weather_mode = models.CharField(max_length=2, default='00')

    # 강수형태 (nullable, CHAR 1)
    pty = models.CharField(max_length=1, null=True, blank=True)

    # 최저기온 (nullable)
    tmn = models.FloatField(null=True, blank=True)

    # 습도 (nullable)
    reh = models.IntegerField(null=True, blank=True)

    # 강수량 (nullable, '12.0mm' 또는 '강수없음' 형식)
    pcp = models.CharField(max_length=10, null=True, blank=True)

    # 지표면 온도 (nullable)
    ground_temp = models.FloatField(null=True, blank=True)

    # 작업(처리) 일시
    processed_at = models.DateTimeField(null=True, blank=True)  # 작업이 발생하면 이 필드에 처리 시간을 기록

    TMP = models.FloatField(null=True, blank=True)

    REH2 = models.IntegerField(null=True, blank=True)  # 현재 습도 저장용



    def __str__(self):
        return f"{self.mac_address} - {self.start_date} {self.start_time}"

    class Meta:
        verbose_name = 'Operation History'
        verbose_name_plural = 'Operation Histories'
        unique_together = ('mac_address', 'start_date', 'start_time')  # 복합 키 설정
        auto_created = False

