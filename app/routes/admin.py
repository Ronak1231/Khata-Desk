from types import SimpleNamespace

from flask import Blueprint, render_template, request, redirect, url_for, flash, session
from flask_login import login_required, current_user
from app.services.license_client import LicenseServiceError, api_request

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')

@admin_bp.before_request
@login_required
def require_admin():
    if not current_user.is_admin:
        flash('You do not have permission to access the admin panel.', 'danger')
        return redirect(url_for('dashboard.index'))

@admin_bp.route('/users')
def users():
    license_info = None
    try:
        result = api_request('GET', '/v1/users', access_token=session.get('license_access_token'))
        users = [SimpleNamespace(**user) for user in result['users']]
    except LicenseServiceError as error:
        flash(str(error), 'danger')
        users = []
    try:
        license_info = api_request('GET', '/v1/license', access_token=session.get('license_access_token'))['license']
    except LicenseServiceError as error:
        flash(str(error), 'danger')
    return render_template('admin/users.html', users=users, license_info=license_info)

@admin_bp.route('/users/add', methods=['POST'])
def add_user():
    full_name = request.form.get('full_name', '').strip()
    username = request.form.get('username', '').strip()
    email = request.form.get('email', '').strip().lower()
    password = request.form.get('password', '')
    role = request.form.get('role', 'user')
    try:
        api_request(
            'POST',
            '/v1/users',
            {
                'full_name': full_name,
                'username': username,
                'email': email,
                'password': password,
                'role': role,
            },
            access_token=session.get('license_access_token'),
        )
        flash(f'{role.title()} account {full_name} added.', 'success')
    except LicenseServiceError as error:
        flash(str(error), 'danger')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/password', methods=['POST'])
def change_password(user_id):
    password = request.form.get('password', '')
    try:
        api_request(
            'PATCH',
            f'/v1/users/{user_id}',
            {'password': password},
            access_token=session.get('license_access_token'),
        )
        flash('The user password has been changed.', 'success')
    except LicenseServiceError as error:
        flash(str(error), 'danger')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
def delete_user(user_id):
    try:
        api_request(
            'DELETE',
            f'/v1/users/{user_id}',
            access_token=session.get('license_access_token'),
        )
        flash('The user account has been deleted.', 'success')
    except LicenseServiceError as error:
        flash(str(error), 'danger')
    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/toggle', methods=['POST'])
def toggle_user(user_id):
    try:
        result = api_request('GET', '/v1/users', access_token=session.get('license_access_token'))
        user = next((item for item in result['users'] if item['id'] == user_id), None)
        if not user:
            flash('User not found for this license.', 'danger')
        elif user['is_admin']:
            flash('The license administrator cannot be disabled here.', 'warning')
        else:
            updated = api_request(
                'PATCH',
                f'/v1/users/{user_id}',
                {'is_active': not user['is_active']},
                access_token=session.get('license_access_token'),
            )
            status = 'activated' if updated['user']['is_active'] else 'deactivated'
            flash(f'User {user["full_name"]} has been {status}.', 'success')
    except LicenseServiceError as error:
        flash(str(error), 'danger')
    return redirect(url_for('admin.users'))
