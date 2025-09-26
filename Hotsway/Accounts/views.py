from django.db import transaction
from django.shortcuts import render, get_object_or_404, redirect
from django.utils import timezone
from django.core.exceptions import ValidationError
from django.contrib.auth import get_user_model, password_validation
import json
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.urls import reverse
from django.shortcuts import render, redirect, get_object_or_404
from django.contrib import messages
from django.contrib.admin.views.decorators import staff_member_required
from django.contrib.auth import get_user_model
from django.contrib.auth.decorators import login_required, permission_required
from django.db.models import ProtectedError

User = get_user_model()

@login_required
@permission_required('auth.delete_user', raise_exception=True)
def user_select(request):
    if request.method == 'POST':
        action = request.POST.get('action')
        if action == 'delete':
            username = request.POST.get('username', '').strip()
            target = get_object_or_404(User, username=username)

            # 안전장치
            if target.pk == request.user.pk:
                messages.error(request, '본인 계정은 여기서 삭제할 수 없어요.')
                return redirect('accounts:user-select')   # ← 소문자 namespace
            if getattr(target, 'is_superuser', False):
                messages.error(request, '슈퍼유저는 삭제할 수 없어요.')
                return redirect('accounts:user-select')   # ← 소문자 namespace

            try:
                target.delete()
                messages.success(request, f'{username} 계정을 삭제했습니다.')
            except ProtectedError as e:
                messages.error(request, f'연결된 데이터 때문에 삭제할 수 없습니다: {e}')
            return redirect('accounts:user-select')       # ← 소문자 namespace

    users = User.objects.all().order_by('username')
    return render(request, 'accounts/user_select.html', {'users': users})  # ← 소문자 템플릿 폴더

# ---- 임시 API 뷰 (서버 복구용) ----
from django.http import JsonResponse

@csrf_exempt
@require_POST
def api_signup(request):
    return JsonResponse({"status": "error", "message": "api_signup 아직 구현 안됨"})


@staff_member_required
def signup_page(request):
    """관리자 전용: 회원 등록 화면 (간단 템플릿 렌더)"""
    return render(request, "accounts/signup.html")
from Accounts.models import Device
import re

@staff_member_required
@staff_member_required
@staff_member_required
def device_register_page(request):
    """
    관리자 전용: 기기 등록 (GET: 폼 표시, POST: 저장)
    템플릿: accounts/device_register.html (users/form/errors/messages 사용)
    """
    # 공통: 일반 사용자 목록 (드롭다운)
    users = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).order_by("username")

    if request.method == "POST":
        form = {
            "username": (request.POST.get("username") or "").strip(),
            "mac_address": (request.POST.get("mac_address") or "").strip(),
            "device_name": (request.POST.get("device_name") or "").strip(),
        }
        errors = {}

        # 1) 사용자 검증
        if not form["username"]:
            errors["username"] = "사용자를 선택하세요."
        elif not User.objects.filter(username=form["username"], is_active=True).exists():
            errors["username"] = "존재하지 않는 사용자입니다."

        # 2) MAC 정규화 & 검증
        raw = form["mac_address"].upper().replace("-", ":")
        raw = re.sub(r"[^0-9A-F:]", "", raw)
        hex_only = re.sub(r":", "", raw)
        if len(hex_only) == 12 and all(c in "0123456789ABCDEF" for c in hex_only):
            norm_mac = ":".join([hex_only[i:i+2] for i in range(0, 12, 2)])
        else:
            norm_mac = raw  # 그대로 두고 에러 유도
        form["mac_address"] = norm_mac
        if not re.fullmatch(r"([0-9A-F]{2}:){5}[0-9A-F]{2}", norm_mac or ""):
            errors["mac_address"] = "MAC 주소 형식이 올바르지 않습니다. 예) AA:BB:CC:DD:EE:FF"

        # 3) 기기 이름
        if not form["device_name"]:
            errors["device_name"] = "기기 이름을 입력하세요."

        # 4) 중복 체크 (MAC 기준)
        if not errors and Device.objects.filter(mac_address=norm_mac).exists():
            errors["mac_address"] = "이미 등록된 MAC 주소입니다."

        if errors:
            return render(request, "accounts/device_register.html", {
                "users": users,
                "form": form,
                "errors": errors,
                "messages": [],
            })

        # 5) 저장
        Device.objects.create(
            username=form["username"],          # Device.username = 문자열 필드(확인됨)
            mac_address=norm_mac,
            device_name=form["device_name"],
            registered_at=timezone.now(),       # 필드가 있으면 기록, 없으면 무시되어도 무해
        )
        messages.success(request, f"기기 '{form['device_name']}'가 등록되었습니다.")
        return redirect(request.path)  # 새로고침시 중복 POST 방지

    # GET
    return render(request, "accounts/device_register.html", {
        "users": users,
        "form": {},
        "errors": {},
        "messages": [],
    })

@staff_member_required
def user_select_page(request):
    """관리자 전용: 일반 사용자 목록 → 수정/삭제"""
    users = User.objects.filter(is_staff=False).order_by('username')
    if request.method == "POST":
        action   = request.POST.get("action")
        username = (request.POST.get("username") or "").strip()
        if not username:
            messages.error(request, "사용자를 선택하세요.")
            return redirect('accounts:user-select')

        if action == "delete":
            deleted_devices, _ = Device.objects.filter(username=username).delete()
            deleted_users, _   = User.objects.filter(username=username, is_staff=False).delete()
            if deleted_users:
                messages.success(request, f"사용자 '{username}' 및 관련 기기 {deleted_devices}대가 삭제되었습니다.")
            else:
                messages.error(request, f"사용자 '{username}'를 찾지 못해 삭제하지 못했습니다.")
            return redirect('accounts:user-select')

        return redirect('accounts:user-edit', username=username)

    return render(request, 'accounts/user_select.html', {'users': users})
@staff_member_required
def user_edit_page(request, username):
    """관리자 전용: 회원 정보 수정/삭제 (+ Device.username 동기화)"""
    user = get_object_or_404(User, username=username, is_staff=False)

    if request.method == "POST":
        action = request.POST.get("action")

        if action == "delete":
            uname = user.username
            Device.objects.filter(username=uname).delete()
            user.delete()
            messages.success(request, f"사용자 '{uname}' 및 관련 기기가 삭제되었습니다.")
            return redirect('accounts:user-select')

        new_username  = (request.POST.get("username") or "").strip()
        email         = (request.POST.get("email") or "").strip()
        company_name  = (request.POST.get("company_name") or "").strip()
        address       = (request.POST.get("address") or "").strip()
        office_phone  = (request.POST.get("office_phone") or "").strip()
        mobile_number = (request.POST.get("mobile_number") or "").strip()
        is_active_val = request.POST.get("is_active") == "on"

        errors = {}
        if not new_username:
            errors["username"] = "아이디를 입력하세요."
        elif new_username != user.username and User.objects.filter(username=new_username).exists():
            errors["username"] = "이미 사용 중인 아이디입니다."

        if email and User.objects.exclude(pk=user.pk).filter(email=email).exists():
            errors["email"] = "이미 사용 중인 이메일입니다."

        if errors:
            ctx = {"obj": user, "errors": errors, "form": {
                "username": new_username or user.username,
                "email": email,
                "company_name": company_name,
                "address": address,
                "office_phone": office_phone,
                "mobile_number": mobile_number,
                "is_active": is_active_val,
            }}
            return render(request, "accounts/user_edit.html", ctx)

        old_username = user.username
        user.username      = new_username
        user.email         = email
        user.company_name  = company_name or "Unknown Company"
        user.address       = address or "Unknown Address"
        user.office_phone  = office_phone or "000-000-0000"
        user.mobile_number = mobile_number or "000-000-0000"
        user.is_active     = is_active_val
        user.save()

        if old_username != new_username:
            Device.objects.filter(username=old_username).update(username=new_username)

        messages.success(request, "회원 정보가 저장되었습니다.")
        return redirect("accounts:user-edit", username=user.username)

    ctx = {"obj": user, "form": {
        "username": user.username,
        "email": user.email,
        "company_name": user.company_name,
        "address": user.address,
        "office_phone": user.office_phone,
        "mobile_number": user.mobile_number,
        "is_active": user.is_active,
    }}
    return render(request, "accounts/user_edit.html", ctx)
# ===== override: api_signup (final) =====
import json
from django.http import JsonResponse
from django.views.decorators.http import require_POST
from django.views.decorators.csrf import csrf_exempt
from django.contrib.auth import get_user_model, password_validation
from django.core.exceptions import ValidationError

@csrf_exempt
@require_POST
def api_signup(request):
    # 관리자용 회원 등록 API
    User = get_user_model()
    try:
        # 1) 입력 파싱 (JSON 또는 x-www-form-urlencoded)
        if request.content_type and "application/json" in request.content_type:
            try:
                payload = json.loads(request.body.decode("utf-8"))
            except json.JSONDecodeError:
                return JsonResponse({"ok": False, "error": "INVALID_JSON"}, status=400)
            username     = (payload.get("username") or "").strip()
            email        = (payload.get("email") or "").strip()
            password1    = payload.get("password1") or ""
            password2    = payload.get("password2") or ""
            company_name = (payload.get("company_name") or "Unknown Company").strip()
        else:
            username     = (request.POST.get("username") or "").strip()
            email        = (request.POST.get("email") or "").strip()
            password1    = request.POST.get("password1") or ""
            password2    = request.POST.get("password2") or ""
            company_name = (request.POST.get("company_name") or "Unknown Company").strip()

        # 2) 검증
        if not username:
            return JsonResponse({"ok": False, "error": "USERNAME_REQUIRED"}, status=400)
        if password1 != password2:
            return JsonResponse({"ok": False, "error": "PASSWORD_MISMATCH"}, status=400)
        try:
            password_validation.validate_password(password1)
        except ValidationError as e:
            return JsonResponse({"ok": False, "error": "PASSWORD_INVALID", "messages": e.messages}, status=400)
        if User.objects.filter(username=username).exists():
            return JsonResponse({"ok": False, "error": "USERNAME_TAKEN"}, status=400)
        if email and User.objects.filter(email=email).exists():
            return JsonResponse({"ok": False, "error": "EMAIL_TAKEN"}, status=400)

        # 3) 생성 + 회사명 저장
        user = User.objects.create_user(username=username, email=email or None, password=password1)
        if hasattr(user, "company_name"):
            user.company_name = company_name
            user.save()

        # 4) 성공 응답
        return JsonResponse({
            "ok": True,
            "user": {
                "pk": user.pk,
                "username": user.username,
                "email": user.email,
                "company_name": getattr(user, "company_name", None),
            }
        }, status=201)
    except Exception as e:
        return JsonResponse({"ok": False, "error": "EXCEPTION", "detail": str(e)}, status=400)
# ===== /override =====

@staff_member_required
def device_delete(request, mac):
    """
    관리자 전용: 단건 삭제 (GET: 확인 화면 렌더, POST: 삭제 실행)
    템플릿: accounts/device_delete.html
    """
    device = get_object_or_404(Device, mac_address=mac)

    if request.method == "POST":
        with transaction.atomic():
            device.delete()
        messages.success(request, f"기기({mac})가 삭제되었습니다.")
        # 필요에 따라 목록/완료 페이지로 변경 가능
        return redirect("accounts:device-delete-done")

    return render(request, "accounts/device_delete.html", {"device": device})


@staff_member_required
def device_delete_done(request):
    # 간단 완료 페이지 (템플릿 없이 메시지만 보여도 무방)
    return render(request, "accounts/device_delete_done.html")

@staff_member_required
def device_delete_page(request):
    """
    관리자 전용:
    - GET: ?username=... 지정 시 그 계정의 기기 목록 표시
    - POST: 체크된 mac_address 삭제 후 같은 페이지로 리다이렉트
    템플릿: accounts/device_delete.html
    """
    users = User.objects.filter(is_active=True, is_staff=False, is_superuser=False).order_by("username")

    selected_username = (request.GET.get("username") or request.POST.get("username") or "").strip()
    devices = Device.objects.none()
    if selected_username:
        devices = Device.objects.filter(username=selected_username).order_by("device_name", "mac_address")

    if request.method == "POST":
        mac_list = request.POST.getlist("mac_address")
        if not selected_username:
            messages.error(request, "계정을 선택하세요.")
        elif not mac_list:
            messages.error(request, "삭제할 기기를 선택하세요.")
        else:
            with transaction.atomic():
                deleted_count, _ = Device.objects.filter(
                    username=selected_username, mac_address__in=mac_list
                ).delete()
            messages.success(request, f"{selected_username}의 기기 {deleted_count}대가 삭제되었습니다.")
        return redirect(f"{request.path}?username={selected_username}")

    return render(request, "accounts/device_delete.html", {
        "users": users,
        "selected_username": selected_username,
        "devices": devices,
    })
