from flask import Blueprint, abort, current_app, flash, redirect, render_template, request, url_for
from flask_login import current_user, login_required

from app.services.connection_service import (
    ConnectionConfigurationError,
    add_connection,
    delete_connection,
    list_connections,
    select_connection,
    update_connection,
)


connections_bp = Blueprint('connections', __name__, url_prefix='/admin/connections')


@connections_bp.before_request
@login_required
def require_local_admin():
    if current_app.config.get('APP_MODE') != 'local':
        abort(404)
    if not current_user.is_admin:
        abort(403)


@connections_bp.route('/', methods=['GET'])
def index():
    try:
        connections = list_connections(current_app.config['DATA_DIR'])
    except ConnectionConfigurationError as error:
        flash(str(error), 'danger')
        connections = []
    database_uri = current_app.config['SQLALCHEMY_DATABASE_URI']
    using_shared_source = database_uri.startswith('postgresql+psycopg://')
    return render_template(
        'admin/connections.html',
        connections=connections,
        using_shared_source=using_shared_source,
    )


@connections_bp.route('/', methods=['POST'])
def create():
    try:
        add_connection(
            current_app.config['DATA_DIR'],
            request.form.get('name', ''),
            request.form.get('database_url', ''),
        )
        flash('The PostgreSQL connection was tested and saved. Select it below to use it after restarting Khata Desk.', 'success')
    except ConnectionConfigurationError as error:
        flash(str(error), 'danger')
    return redirect(url_for('connections.index'))


@connections_bp.route('/<connection_id>/select', methods=['POST'])
def select(connection_id):
    try:
        select_connection(current_app.config['DATA_DIR'], connection_id)
        flash('This shared database is selected for the next startup. Close and reopen Khata Desk to switch.', 'success')
    except ConnectionConfigurationError as error:
        flash(str(error), 'danger')
    return redirect(url_for('connections.index'))


@connections_bp.route('/local/select', methods=['POST'])
def select_local():
    try:
        select_connection(current_app.config['DATA_DIR'], None)
        flash('Local SQLite is selected for the next startup. Close and reopen Khata Desk to switch.', 'success')
    except ConnectionConfigurationError as error:
        flash(str(error), 'danger')
    return redirect(url_for('connections.index'))


@connections_bp.route('/<connection_id>/delete', methods=['POST'])
def delete(connection_id):
    try:
        delete_connection(current_app.config['DATA_DIR'], connection_id)
        flash('The saved database connection was deleted.', 'success')
    except ConnectionConfigurationError as error:
        flash(str(error), 'danger')
    return redirect(url_for('connections.index'))


@connections_bp.route('/<connection_id>/update', methods=['POST'])
def update(connection_id):
    try:
        update_connection(
            current_app.config['DATA_DIR'],
            connection_id,
            request.form.get('name', ''),
            request.form.get('database_url'),
        )
        flash('The database source settings were updated. Close and reopen Khata Desk if it is selected.', 'success')
    except ConnectionConfigurationError as error:
        flash(str(error), 'danger')
    return redirect(url_for('connections.index'))
