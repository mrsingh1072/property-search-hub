"""Broker applications, approved sign-in and local-admin account review."""
import asyncio
import os
import re
import uuid
from pathlib import Path

from fastapi import APIRouter, HTTPException, Request, Response
from fastapi.responses import HTMLResponse
from pydantic import BaseModel, Field
from api import staff_auth
from city_config import AREAS
from database.staff_scope import current_staff

router = APIRouter()
TEMPLATES = Path(__file__).parent / 'templates'


class BrokerApplication(BaseModel):
    name: str = Field(min_length=2, max_length=120)
    email: str = Field(min_length=5, max_length=254)
    phone: str = Field(min_length=10, max_length=20)
    agency: str = Field(default='', max_length=160)
    verification_reference: str = Field(default='', max_length=200)
    areas: list[str] = Field(default_factory=list, max_length=30)


class Credentials(BaseModel):
    username: str = Field(default='', max_length=254)
    email: str = Field(default='', max_length=254)
    password: str = Field(min_length=1, max_length=128)


class BrokerReview(BaseModel):
    action: str
    note: str = Field(default='', max_length=1000)


def public_profile(broker):
    return {key: broker.get(key) for key in ('id', 'name', 'email', 'phone', 'agency', 'areas', 'approval_status', 'is_active', 'created_at', 'reviewed_at')}


def set_session(response, token):
    response.set_cookie(staff_auth.COOKIE_NAME, token, httponly=True, samesite='strict', max_age=3600,
                        secure=os.environ.get('PUBLIC_BASE_URL', '').startswith('https://'))
    response.headers['Cache-Control'] = 'no-store'


@router.get('/broker/apply', response_class=HTMLResponse)
async def apply_page():
    return HTMLResponse((TEMPLATES / 'broker_apply.html').read_text(encoding='utf-8'))


@router.post('/broker/apply', status_code=201)
def apply_broker(payload: BrokerApplication, request: Request):
    staff_auth.rate_limit(request, 'broker-application', maximum=5)
    email = payload.email.strip().lower()
    phone = re.sub(r'\D', '', payload.phone)
    if phone.startswith('91') and len(phone) == 12:
        phone = phone[2:]
    if not re.fullmatch(r'[^\s@]+@[^\s@]+\.[^\s@]+', email) or not re.fullmatch(r'[6-9]\d{9}', phone):
        raise HTTPException(400, 'Enter a valid email and Indian mobile number')
    if not payload.name.strip() or any(not area.strip() or len(area) > 100 for area in payload.areas):
        raise HTTPException(400, 'Enter valid profile and locality details')
    client = staff_auth.service_client()
    try:
        if client.table('brokers').select('id').eq('email', email).limit(1).execute().data:
            raise HTTPException(409, 'An application or broker account already uses this email or phone. No new application was submitted. Sign in with your broker email, or use different details for a new application.')
        if client.table('brokers').select('id').eq('phone', phone).limit(1).execute().data:
            raise HTTPException(409, 'An application or broker account already uses this email or phone. No new application was submitted. Sign in with your broker email, or use different details for a new application.')
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, 'Broker applications are unavailable. Ask admin to apply migration 007.')
    user_id = None
    try:
        # No email is sent here. Admin verifies the applicant before confirming access.
        user = client.auth.admin.create_user({'email': email, 'email_confirm': False}).user
        if not user:
            raise ValueError('Account was not created')
        user_id = str(user.id)
        row = {'id': 'broker_' + uuid.uuid4().hex, 'auth_user_id': user_id,
               'name': payload.name.strip(), 'email': email, 'phone': phone,
               'agency': payload.agency.strip(), 'verification_reference': payload.verification_reference.strip(),
               'areas': list(dict.fromkeys(area.strip() for area in payload.areas)) or list(AREAS),
               'approval_status': 'pending', 'is_active': False}
        client.table('brokers').insert(row).execute()
    except Exception:
        if user_id:
            try:
                client.auth.admin.delete_user(user_id)
            except Exception:
                pass
        raise HTTPException(400, 'Could not submit application. Check your details or contact ApnaGhar admin.')
    return {'ok': True, 'status': 'pending', 'application_id': row['id'], 'message': 'Application submitted. ApnaGhar admin must verify and approve your account before you can sign in.'}


class BrokerOtpRequest(BaseModel):
    email: str = Field(min_length=5, max_length=254)


class BrokerOtpVerify(BrokerOtpRequest):
    code: str = Field(min_length=1, max_length=6)


def approved_account(email):
    from api.auth import normalize_email
    email = normalize_email(email)
    if not email:
        raise HTTPException(400, 'Enter a valid email')
    try:
        rows = staff_auth.service_client().table('brokers').select('*').eq('email', email).limit(1).execute().data or []
    except Exception:
        raise HTTPException(503, 'Broker login is unavailable. Check migration 007.')
    if not rows or not rows[0].get('auth_user_id'):
        raise HTTPException(403, 'An approved broker account is required. Apply or contact ApnaGhar admin.')
    broker = rows[0]
    if broker.get('approval_status') != 'approved' or not broker.get('is_active'):
        raise HTTPException(403, 'Your broker account is not currently approved. Contact ApnaGhar admin.')
    return broker


@router.post('/broker/otp/request')
def broker_request_code(payload: BrokerOtpRequest, request: Request):
    from api.auth import request_otp
    staff_auth.rate_limit(request, 'broker-code-request')
    broker = approved_account(payload.email)
    if not request_otp(broker['email'], purpose='broker'):
        raise HTTPException(503, 'Could not send the code. Wait 60 seconds before retrying. Ask admin to check email delivery settings.')
    return {'ok': True, 'message': 'Code sent. It expires in 10 minutes.'}


@router.post('/broker/auth')
@router.post('/broker/otp/verify')
def broker_sign_in(payload: BrokerOtpVerify, request: Request, response: Response):
    from api.auth import verify_otp
    staff_auth.rate_limit(request, 'broker-code-verify')
    broker = approved_account(payload.email)
    if not verify_otp(broker['email'], payload.code, purpose='broker'):
        raise HTTPException(401, 'Invalid or expired code. Request a new code after five unsuccessful attempts.')
    token = staff_auth.issue_broker_session(broker)
    set_session(response, token)
    return {'token': token, 'role': 'broker', 'broker': public_profile(broker)}


@router.get('/broker/me')
def broker_me():
    principal = current_staff.get()
    return {'role': principal.role, 'broker_id': principal.broker_id, 'name': principal.name,
            'email': principal.email, 'phone': principal.phone}


@router.post('/broker/logout')
@router.post('/admin/logout')
def logout(response: Response):
    response.delete_cookie(staff_auth.COOKIE_NAME)
    response.headers['Cache-Control'] = 'no-store'
    return {'ok': True}


@router.get('/admin/login', response_class=HTMLResponse)
async def admin_login_page():
    return HTMLResponse((TEMPLATES / 'admin_login.html').read_text(encoding='utf-8'))


@router.post('/admin/auth')
def admin_sign_in(payload: Credentials, request: Request, response: Response):
    staff_auth.rate_limit(request, 'admin-login')
    token = staff_auth.admin_sign_in(payload.username.strip(), payload.password)
    set_session(response, token)
    return {'token': token, 'role': 'admin'}


def _admin_page(template, active, title, script):
    staff_auth.require_admin()
    page = (TEMPLATES / 'admin_base.html').read_text(encoding='utf-8')
    page = page.replace('{{TITLE}}', title).replace('{{CONTENT}}', (TEMPLATES / template).read_text(encoding='utf-8'))
    for name in ('overview', 'properties', 'brokers'):
        page = page.replace('{{' + name.upper() + '_ACTIVE}}', 'active' if name == active else '')
        page = page.replace('{{' + name.upper() + '_CURRENT}}', 'aria-current="page"' if name == active else '')
    page = page.replace('{{PAGE_SCRIPT}}', '/static/admin/' + script)
    return HTMLResponse(page)


@router.get('/admin', response_class=HTMLResponse)
async def admin_page():
    return _admin_page('admin_home.html', 'overview', 'Overview', 'home.js')


@router.get('/admin/properties', response_class=HTMLResponse)
async def admin_properties_page():
    return _admin_page('admin_properties.html', 'properties', 'Properties', 'properties.js')


@router.get('/admin/brokers/manage', response_class=HTMLResponse)
async def admin_brokers_page():
    return _admin_page('admin_brokers.html', 'brokers', 'Brokers', 'brokers.js')


@router.get('/static/admin/{asset}')
async def admin_ui_asset(asset: str):
    assets = {'styles.css': ('admin.css', 'text/css'), 'common.js': ('admin_common.js', 'application/javascript'),
              'home.js': ('admin_dashboard.js', 'application/javascript'), 'properties.js': ('admin_properties.js', 'application/javascript'),
              'brokers.js': ('admin_brokers.js', 'application/javascript')}
    if asset not in assets:
        raise HTTPException(404, 'Asset not found')
    filename, media_type = assets[asset]
    return Response((Path(__file__).parent / 'static' / filename).read_text(encoding='utf-8'),
                    media_type=media_type, headers={'Cache-Control': 'no-cache'})


@router.get('/admin/me')
def admin_identity():
    principal = staff_auth.require_admin()
    return {'name': principal.name, 'role': 'admin'}


@router.get('/static/admin-dashboard.js')
async def admin_dashboard_script():
    return Response((Path(__file__).parent / 'static' / 'admin_dashboard.js').read_text(encoding='utf-8'),
                    media_type='application/javascript', headers={'Cache-Control': 'no-cache'})


@router.get('/admin/summary')
def admin_home_summary():
    staff_auth.require_admin()
    from api.admin_overview import admin_summary
    try:
        return admin_summary(staff_auth.service_client())
    except Exception:
        raise HTTPException(503, 'Admin overview is unavailable. Please try again.')


@router.get('/admin/overview')
def admin_property_overview():
    staff_auth.require_admin()
    from api.admin_overview import property_overview
    try:
        return property_overview(staff_auth.service_client())
    except Exception:
        raise HTTPException(503, 'Property overview is unavailable. Please check the database connection and try again.')


@router.get('/admin/brokers')
def list_applications(status: str = ''):
    staff_auth.require_admin()
    if status and status not in {'pending', 'approved', 'rejected', 'suspended'}:
        raise HTTPException(400, 'Invalid account status')
    try:
        query = staff_auth.service_client().table('brokers').select('*').order('created_at', desc=True)
        if status:
            query = query.eq('approval_status', status)
        rows = query.limit(501).execute().data or []
        has_more = len(rows) > 500
        rows = rows[:500]
        profiles = [{**public_profile(row), 'verification_reference': row.get('verification_reference'),
                     'has_account': bool(row.get('auth_user_id')), 'reviewed_by': row.get('reviewed_by')}
                    for row in rows]
    except Exception:
        raise HTTPException(503, 'Broker review is unavailable. Apply migration 007 in Supabase.')
    return {'brokers': profiles, 'has_more': has_more}


@router.get('/admin/brokers/{broker_id}/reviews')
def broker_review_history(broker_id: str):
    staff_auth.require_admin()
    try:
        client = staff_auth.service_client()
        broker = client.table('brokers').select('id').eq('id', broker_id).limit(1).execute().data
        if not broker:
            raise HTTPException(404, 'Broker account not found')
        rows = (client.table('broker_reviews').select('action,reviewer,note,created_at')
                .eq('broker_id', broker_id).order('created_at', desc=True).limit(20).execute().data or [])
    except HTTPException:
        raise
    except Exception:
        raise HTTPException(503, 'Review history is unavailable. Please try again.')
    return {'reviews': [{key: row.get(key) for key in ('action', 'reviewer', 'note', 'created_at')} for row in rows]}


@router.post('/admin/brokers/{broker_id}/review')
def review_broker(broker_id: str, payload: BrokerReview):
    principal = staff_auth.require_admin()
    if payload.action not in {'approved', 'rejected', 'suspended'}:
        raise HTTPException(400, 'Invalid review action')
    client = staff_auth.service_client()
    rows = client.table('brokers').select('*').eq('id', broker_id).limit(1).execute().data or []
    if not rows or not rows[0].get('auth_user_id'):
        raise HTTPException(404, 'Broker account not found')
    try:
        if payload.action == 'approved':
            # Approval means the admin has checked identity/contact information.
            client.auth.admin.update_user_by_id(rows[0]['auth_user_id'], {'email_confirm': True})
        client.rpc('review_broker_application', {'target_broker_id': broker_id, 'next_status': payload.action,
            'reviewer_name': principal.name, 'review_note': payload.note.strip()}).execute()
    except Exception:
        raise HTTPException(503, 'Could not save broker review. Check Supabase setup and try again.')
    return {'ok': True, 'status': payload.action}
