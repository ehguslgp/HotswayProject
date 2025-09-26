# redirect 함수를 가져옵니다. 로그인되지 않은 사용자를 로그인 페이지로 리디렉트하는 데 사용됩니다.
from django.shortcuts import redirect 
# settings 모듈을 가져옵니다. 프로젝트의 설정값을 읽어오는데 사용됩니다.
from django.conf import settings
# 정규표현식 모듈을 가져옵니다. URL 패턴을 매칭하는 데 사용됩니다.
import re 

# 로그인하지 않은 사용자가 접근해도 되는 URL 목록을 정규표현식으로 정의합니다.
EXEMPT_URLS = [re.compile(settings.LOGIN_URL.lstrip('/'))]

class LoginRequiredMiddleware:
    # 미들웨어 초기화 메서드입니다. get_response는 Django가 제공하는 기본 응답 처리 함수입니다.
    def __init__(self, get_response):
        self.get_response = get_response  # 기본 응답 처리 함수를 저장합니다.

        # 설정에 LOGIN_EXEMPT_URLS가 정의되어 있다면, 이를 EXEMPT_URLS 목록에 추가합니다.
        if hasattr(settings, 'LOGIN_EXEMPT_URLS'):
            EXEMPT_URLS.extend([re.compile(expr) for expr in settings.LOGIN_EXEMPT_URLS])

    # 미들웨어의 핵심 로직을 처리하는 메서드입니다.
    def __call__(self, request):
        # API 경로는 로그인 강제 미들웨어 우회
        if request.path_info.startswith('/api/'):
            return self.get_response(request)
        try:
            # 사용자가 로그인하지 않은 경우
            if not request.user.is_authenticated:
                # 요청된 URL 경로에서 첫 번째 슬래시를 제거하여 path에 저장합니다.
                path = request.path_info.lstrip('/')

                # EXEMPT_URLS 목록에 있는 패턴과 매칭되지 않는다면
                if not any(m.match(path) for m in EXEMPT_URLS):
                    # 로그인 페이지로 리디렉트합니다.
                    return redirect(settings.LOGIN_URL)
        except Exception as e:
            print(f"Error: {e}")  # 콘솔에 에러 메시지를 출력합니다.        

        # 사용자가 로그인했거나, 예외 URL에 해당하는 경우 기본 응답을 반환합니다.
        response = self.get_response(request)
        return response
