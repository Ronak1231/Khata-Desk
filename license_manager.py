import ctypes
import hmac
import os
import secrets
import sys
import threading
import time
import tkinter as tk
import webbrowser
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from tkinter import messagebox, simpledialog, ttk
from urllib.parse import parse_qs, urlencode, urlparse

import requests


API_URL = os.environ.get('LICENSE_API_URL', 'https://khata-desk.onrender.com').rstrip('/')


class OAuthCallbackHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        parsed_path = urlparse(self.path)
        if parsed_path.path != '/oauth/callback':
            self.send_response(404)
            self.end_headers()
            return
        query = parse_qs(parsed_path.query)
        returned_state = query.get('state', [''])[0]
        ticket = query.get('ticket', [''])[0]
        if not hmac.compare_digest(returned_state, self.server.expected_state) or not ticket:
            self.server.auth_error = 'Google sign-in could not be verified. Close this window and try again.'
            self._respond(400, 'Sign-in could not be verified. You can close this tab.')
        else:
            self.server.auth_ticket = ticket
            self._respond(200, 'Khata Desk License Manager is signed in. You can close this tab.')
        self.server.auth_complete.set()

    def _respond(self, status, message):
        content = f'<!doctype html><html><head><meta charset="utf-8"><title>Khata Desk</title></head><body><h2>{message}</h2></body></html>'.encode('utf-8')
        self.send_response(status)
        self.send_header('Content-Type', 'text/html; charset=utf-8')
        self.send_header('Content-Length', str(len(content)))
        self.end_headers()
        self.wfile.write(content)

    def log_message(self, format_string, *args):
        return


class LicenseManager:
    def __init__(self, root):
        self.root = root
        self.root.title('Khata Desk License Manager')
        self.root.geometry('1000x680')
        self.root.minsize(820, 560)
        self.access_token = None
        self.licenses = {}
        self.accounts = {}
        self.status = tk.StringVar(value='Not signed in')
        self._build_ui()

    def _build_ui(self):
        root_frame = ttk.Frame(self.root, padding=18)
        root_frame.pack(fill='both', expand=True)

        header = ttk.Frame(root_frame)
        header.pack(fill='x', pady=(0, 14))
        ttk.Label(header, text='Khata Desk License Manager', font=('Segoe UI', 18, 'bold')).pack(side='left')
        ttk.Label(header, textvariable=self.status).pack(side='left', padx=18)
        self.sign_in_button = ttk.Button(header, text='Sign in with Google', command=self.start_sign_in)
        self.sign_in_button.pack(side='right')

        actions = ttk.Frame(root_frame)
        actions.pack(fill='x', pady=(0, 10))
        self.refresh_button = ttk.Button(actions, text='Refresh', command=self.refresh, state='disabled')
        self.refresh_button.pack(side='left', padx=(0, 6))
        self.create_button = ttk.Button(actions, text='Create license', command=self.create_license, state='disabled')
        self.create_button.pack(side='left', padx=6)
        self.limits_button = ttk.Button(actions, text='Change limits', command=self.change_limits, state='disabled')
        self.limits_button.pack(side='left', padx=6)
        self.toggle_button = ttk.Button(actions, text='Enable / disable', command=self.toggle_license, state='disabled')
        self.toggle_button.pack(side='left', padx=6)
        self.delete_button = ttk.Button(actions, text='Delete license', command=self.delete_license, state='disabled')
        self.delete_button.pack(side='left', padx=6)
        self.release_button = ttk.Button(actions, text='Release selected PC', command=self.release_device, state='disabled')
        self.release_button.pack(side='right')
        self.accounts_button = ttk.Button(actions, text='Manage accounts', command=self.manage_accounts, state='disabled')
        self.accounts_button.pack(side='right', padx=6)
        self.show_key_button = ttk.Button(actions, text='Show license key', command=self.show_license_key, state='disabled')
        self.show_key_button.pack(side='right', padx=6)

        license_frame = ttk.LabelFrame(root_frame, text='Licenses', padding=8)
        license_frame.pack(fill='both', expand=True)
        license_columns = ('customer', 'edition', 'status', 'users', 'pcs', 'created')
        self.license_tree = ttk.Treeview(license_frame, columns=license_columns, show='headings', height=11)
        for name, title, width in (
            ('customer', 'Customer / company', 230),
            ('edition', 'Edition', 90),
            ('status', 'Status', 100),
            ('users', 'Users / cap', 120),
            ('pcs', 'PCs / cap', 120),
            ('created', 'Created', 150),
        ):
            self.license_tree.heading(name, text=title)
            self.license_tree.column(name, width=width, anchor='w')
        self.license_tree.pack(fill='both', expand=True)
        self.license_tree.bind('<<TreeviewSelect>>', self._selection_changed)

        device_frame = ttk.LabelFrame(root_frame, text='Activated PCs for selected license', padding=8)
        device_frame.pack(fill='both', expand=True, pady=(12, 0))
        device_columns = ('computer', 'status', 'last_seen')
        self.device_tree = ttk.Treeview(device_frame, columns=device_columns, show='headings', height=6)
        for name, title, width in (
            ('computer', 'Computer', 360),
            ('status', 'Status', 120),
            ('last_seen', 'Last seen', 220),
        ):
            self.device_tree.heading(name, text=title)
            self.device_tree.column(name, width=width, anchor='w')
        self.device_tree.pack(fill='both', expand=True)

    def start_sign_in(self):
        try:
            callback_server = ThreadingHTTPServer(('127.0.0.1', 0), OAuthCallbackHandler)
            callback_server.expected_state = secrets.token_urlsafe(32)
            callback_server.auth_complete = threading.Event()
            callback_server.auth_ticket = None
            callback_server.auth_error = None
            threading.Thread(target=callback_server.serve_forever, daemon=True).start()
            callback_server.timeout_at = time.monotonic() + 180
            query = urlencode({'port': callback_server.server_port, 'state': callback_server.expected_state})
            webbrowser.open(f'{API_URL}/owner/desktop/start?{query}')
            self.status.set('Waiting for Google sign-in…')
            self.sign_in_button.configure(state='disabled')
            self.root.after(200, self._finish_sign_in, callback_server)
        except OSError as error:
            messagebox.showerror('Sign-in error', str(error), parent=self.root)
            self.sign_in_button.configure(state='normal')

    def _finish_sign_in(self, callback_server):
        if not callback_server.auth_complete.is_set():
            if time.monotonic() >= callback_server.timeout_at:
                callback_server.shutdown()
                callback_server.server_close()
                self.status.set('Sign-in timed out')
                self.sign_in_button.configure(state='normal')
                return
            self.root.after(200, self._finish_sign_in, callback_server)
            return

        callback_server.shutdown()
        callback_server.server_close()
        self.sign_in_button.configure(state='normal')
        if callback_server.auth_error:
            self.status.set('Sign-in failed')
            messagebox.showerror('Sign-in error', callback_server.auth_error, parent=self.root)
            return
        try:
            response = requests.post(
                f'{API_URL}/v1/owner/token',
                json={'ticket': callback_server.auth_ticket},
                timeout=30,
            )
            payload = response.json()
            if not response.ok:
                raise RuntimeError(payload.get('error', 'The license service rejected creator sign-in.'))
            self.access_token = payload['access_token']
            self.status.set('Signed in as platform administrator')
            self._set_controls(True)
            self.refresh()
        except (requests.RequestException, ValueError, KeyError, RuntimeError) as error:
            self.status.set('Sign-in failed')
            messagebox.showerror('Sign-in error', str(error), parent=self.root)

    def _set_controls(self, enabled):
        state = 'normal' if enabled else 'disabled'
        for button in (self.refresh_button, self.create_button, self.limits_button, self.toggle_button, self.delete_button, self.release_button, self.accounts_button, self.show_key_button):
            button.configure(state=state)

    def _request(self, method, path, payload=None):
        response = requests.request(
            method,
            f'{API_URL}{path}',
            json=payload,
            headers={'Authorization': f'Bearer {self.access_token}'},
            timeout=30,
        )
        try:
            result = response.json()
        except ValueError:
            result = {}
        if not response.ok:
            if response.status_code in (401, 403):
                self.access_token = None
                self._set_controls(False)
                self.status.set('Sign in again to continue')
            raise RuntimeError(result.get('error', f'License service returned HTTP {response.status_code}.'))
        return result

    def refresh(self):
        try:
            result = self._request('GET', '/v1/owner/licenses')
            self.licenses = {str(item['id']): item for item in result['licenses']}
            for item in self.license_tree.get_children():
                self.license_tree.delete(item)
            for license_id, item in self.licenses.items():
                self.license_tree.insert('', 'end', iid=license_id, values=(
                    item['name'],
                    'Cloud' if item['edition'] == 'cloud' else 'Local',
                    'Active' if item['is_active'] else 'Disabled',
                    f"{item['active_users']} / {item['max_users']}",
                    (
                        f"{sum(device['is_active'] for device in item['devices'])} / {item['max_devices']}"
                        if item['edition'] == 'local' else 'No cap'
                    ),
                    item['created_at'][:10],
                ))
            self.show_devices()
            self._selection_changed()
        except (requests.RequestException, ValueError, RuntimeError, KeyError) as error:
            messagebox.showerror('License refresh failed', str(error), parent=self.root)

    def _selected_license(self):
        selection = self.license_tree.selection()
        if not selection:
            messagebox.showinfo('Select a license', 'Select a license first.', parent=self.root)
            return None
        return self.licenses.get(selection[0])

    def show_devices(self, event=None):
        for item in self.device_tree.get_children():
            self.device_tree.delete(item)
        license_record = self._selected_license_silent()
        if not license_record:
            return
        for device in license_record['devices']:
            self.device_tree.insert('', 'end', iid=str(device['id']), values=(
                device['label'],
                'Active' if device['is_active'] else 'Released',
                device['last_seen_at'].replace('T', ' ')[:16],
            ))

    def _selection_changed(self, event=None):
        self.show_devices()
        self.show_key_button.configure(
            state='normal' if self._selected_license_silent() else 'disabled'
        )

    def _selected_license_silent(self):
        selection = self.license_tree.selection()
        return self.licenses.get(selection[0]) if selection else None

    def create_license(self):
        dialog = tk.Toplevel(self.root)
        dialog.title('Create license')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill='both', expand=True)
        values = {}
        for row, (key, label, default) in enumerate((
            ('name', 'Customer / company', ''),
            ('max_users', 'User seat limit', '5'),
        )):
            ttk.Label(frame, text=label).grid(row=row, column=0, sticky='w', pady=5, padx=(0, 12))
            entry = ttk.Entry(frame, width=36)
            entry.insert(0, default)
            entry.grid(row=row, column=1, sticky='ew', pady=5)
            values[key] = entry
        ttk.Label(frame, text='License edition').grid(row=2, column=0, sticky='w', pady=5, padx=(0, 12))
        edition = ttk.Combobox(frame, values=('cloud', 'local'), state='readonly', width=33)
        edition.set('cloud')
        edition.grid(row=2, column=1, sticky='ew', pady=5)
        device_label = ttk.Label(frame, text='PC limit (local only)')
        device_label.grid(row=3, column=0, sticky='w', pady=5, padx=(0, 12))
        device_limit = ttk.Entry(frame, width=36)
        device_limit.insert(0, '1')
        device_limit.grid(row=3, column=1, sticky='ew', pady=5)
        values['max_devices'] = device_limit

        def update_device_limit(event=None):
            if edition.get() == 'local':
                device_label.grid()
                device_limit.grid()
            else:
                device_label.grid_remove()
                device_limit.grid_remove()

        edition.bind('<<ComboboxSelected>>', update_device_limit)
        update_device_limit()

        def submit():
            try:
                payload = {
                    'name': values['name'].get().strip(),
                    'max_users': int(values['max_users'].get()),
                    'edition': edition.get(),
                }
                if edition.get() == 'local':
                    payload['max_devices'] = int(values['max_devices'].get())
                result = self._request('POST', '/v1/owner/licenses', payload)
                dialog.destroy()
                self._show_license_key(result['license']['name'], result['license_key'])
                self.refresh()
            except (ValueError, requests.RequestException, RuntimeError, KeyError) as error:
                messagebox.showerror('Could not create license', str(error), parent=dialog)

        ttk.Button(frame, text='Create', command=submit).grid(row=4, column=1, sticky='e', pady=(12, 0))
        dialog.bind('<Return>', lambda event: submit())

    def _show_license_key(self, license_name, license_key):
        dialog = tk.Toplevel(self.root)
        dialog.title('License key created')
        dialog.resizable(False, False)
        dialog.transient(self.root)
        dialog.grab_set()
        frame = ttk.Frame(dialog, padding=18)
        frame.pack(fill='both', expand=True)
        ttk.Label(frame, text=f'License created for {license_name}.', font=('Segoe UI', 10, 'bold')).pack(anchor='w')
        ttk.Label(frame, text='Copy this key or retrieve it later from the selected license.').pack(anchor='w', pady=(6, 12))
        key_value = tk.StringVar(value=license_key)
        key_entry = ttk.Entry(frame, textvariable=key_value, width=58, state='readonly', font=('Consolas', 10))
        key_entry.pack(fill='x', pady=(0, 12))
        key_entry.configure(state='normal')
        key_entry.selection_range(0, 'end')
        key_entry.configure(state='readonly')

        def copy_key():
            dialog.clipboard_clear()
            dialog.clipboard_append(license_key)
            dialog.update()
            self.status.set('License key copied to clipboard')

        buttons = ttk.Frame(frame)
        buttons.pack(fill='x')
        ttk.Button(buttons, text='Copy key', command=copy_key).pack(side='left')
        ttk.Button(buttons, text='Close', command=dialog.destroy).pack(side='right')
        dialog.bind('<Control-c>', lambda event: copy_key())
        key_entry.focus_set()

    def show_license_key(self):
        license_record = self._selected_license()
        if not license_record:
            return
        try:
            result = self._request('GET', f"/v1/owner/licenses/{license_record['id']}/key")
            self._show_license_key(license_record['name'], result['license_key'])
        except (requests.RequestException, RuntimeError, KeyError) as error:
            if 'older license key cannot be recovered' not in str(error):
                messagebox.showerror('License key unavailable', str(error), parent=self.root)
                return
            if not messagebox.askyesno(
                'Replace unrecoverable key?',
                'This older key was stored only as a one-way hash and cannot be displayed. Replace it with a new key? Any copy of the old key will stop working.',
                parent=self.root,
            ):
                return
            try:
                result = self._request(
                    'POST',
                    f"/v1/owner/licenses/{license_record['id']}/key/rotate",
                )
                self._show_license_key(license_record['name'], result['license_key'])
                self.refresh()
            except (requests.RequestException, RuntimeError, KeyError) as rotate_error:
                messagebox.showerror('Could not replace license key', str(rotate_error), parent=self.root)

    def change_limits(self):
        license_record = self._selected_license()
        if not license_record:
            return
        max_users = simpledialog.askinteger('User limit', 'Maximum active users:', initialvalue=license_record['max_users'], minvalue=1, maxvalue=10000, parent=self.root)
        if max_users is None:
            return
        limits = {'action': 'limits', 'max_users': max_users}
        if license_record['edition'] == 'local':
            max_devices = simpledialog.askinteger('PC limit', 'Maximum activated PCs:', initialvalue=license_record['max_devices'], minvalue=1, maxvalue=1000, parent=self.root)
            if max_devices is None:
                return
            limits['max_devices'] = max_devices
        self._change_license(license_record, limits)

    def toggle_license(self):
        license_record = self._selected_license()
        if license_record:
            self._change_license(license_record, {'action': 'toggle'})

    def _change_license(self, license_record, payload):
        try:
            self._request('PATCH', f"/v1/owner/licenses/{license_record['id']}", payload)
            self.refresh()
        except (requests.RequestException, RuntimeError) as error:
            messagebox.showerror('License update failed', str(error), parent=self.root)

    def delete_license(self):
        license_record = self._selected_license()
        if not license_record or not messagebox.askyesno('Delete license', f"Permanently delete '{license_record['name']}', its users, and activations?", parent=self.root):
            return
        try:
            self._request('DELETE', f"/v1/owner/licenses/{license_record['id']}")
            self.refresh()
        except (requests.RequestException, RuntimeError) as error:
            messagebox.showerror('License delete failed', str(error), parent=self.root)

    def release_device(self):
        license_record = self._selected_license_silent()
        device_selection = self.device_tree.selection()
        if not license_record or not device_selection:
            messagebox.showinfo('Select a PC', 'Select a license and one of its PCs first.', parent=self.root)
            return
        device_id = device_selection[0]
        try:
            self._request('DELETE', f"/v1/owner/licenses/{license_record['id']}/devices/{device_id}")
            self.refresh()
        except (requests.RequestException, RuntimeError) as error:
            messagebox.showerror('PC release failed', str(error), parent=self.root)

    def manage_accounts(self):
        license_record = self._selected_license()
        if not license_record:
            return

        dialog = tk.Toplevel(self.root)
        dialog.title(f"Accounts — {license_record['name']}")
        dialog.geometry('820x430')
        dialog.transient(self.root)
        frame = ttk.Frame(dialog, padding=14)
        frame.pack(fill='both', expand=True)
        columns = ('username', 'name', 'email', 'role', 'status')
        tree = ttk.Treeview(frame, columns=columns, show='headings')
        for key, title, width in (
            ('username', 'Username', 130),
            ('name', 'Full name', 180),
            ('email', 'Email', 250),
            ('role', 'Role', 90),
            ('status', 'Status', 90),
        ):
            tree.heading(key, text=title)
            tree.column(key, width=width, anchor='w')
        tree.pack(fill='both', expand=True)
        self.accounts = {}

        def refresh_accounts():
            result = self._request('GET', f"/v1/owner/licenses/{license_record['id']}/users")
            self.accounts = {str(item['id']): item for item in result['users']}
            for row in tree.get_children():
                tree.delete(row)
            for account_id, account in self.accounts.items():
                tree.insert('', 'end', iid=account_id, values=(
                    account['username'], account['full_name'], account['email'],
                    account['role'].title(), 'Active' if account['is_active'] else 'Disabled',
                ))

        def selected_account():
            selection = tree.selection()
            if not selection:
                messagebox.showinfo('Select an account', 'Select an account first.', parent=dialog)
                return None
            return self.accounts.get(selection[0])

        def add_account():
            form = tk.Toplevel(dialog)
            form.title('Create account')
            form.resizable(False, False)
            form.transient(dialog)
            form.grab_set()
            form_frame = ttk.Frame(form, padding=16)
            form_frame.pack(fill='both', expand=True)
            fields = {}
            for row, (key, label) in enumerate((
                ('username', 'Username'), ('full_name', 'Full name'),
                ('email', 'Email'), ('password', 'Temporary password'),
            )):
                ttk.Label(form_frame, text=label).grid(row=row, column=0, sticky='w', pady=5, padx=(0, 10))
                entry = ttk.Entry(form_frame, width=38, show='*' if key == 'password' else '')
                entry.grid(row=row, column=1, sticky='ew', pady=5)
                fields[key] = entry
            ttk.Label(form_frame, text='Role').grid(row=4, column=0, sticky='w', pady=5, padx=(0, 10))
            role = ttk.Combobox(form_frame, values=('user', 'admin'), state='readonly', width=35)
            role.set('user')
            role.grid(row=4, column=1, sticky='ew', pady=5)

            def submit():
                try:
                    self._request('POST', f"/v1/owner/licenses/{license_record['id']}/users", {
                        key: entry.get().strip() if key != 'password' else entry.get()
                        for key, entry in fields.items()
                    } | {'role': role.get()})
                    form.destroy()
                    refresh_accounts()
                    self.refresh()
                except (requests.RequestException, RuntimeError, ValueError) as error:
                    messagebox.showerror('Account creation failed', str(error), parent=form)

            ttk.Button(form_frame, text='Create account', command=submit).grid(row=5, column=1, sticky='e', pady=(12, 0))

        def reset_password():
            account = selected_account()
            if not account:
                return
            password = simpledialog.askstring(
                'Set password', f"New password for {account['username']}:",
                show='*', parent=dialog,
            )
            if password is None:
                return
            try:
                self._request('PATCH', f"/v1/owner/licenses/{license_record['id']}/users/{account['id']}", {
                    'password': password,
                })
                messagebox.showinfo('Password updated', 'The account password was updated.', parent=dialog)
            except (requests.RequestException, RuntimeError, ValueError) as error:
                messagebox.showerror('Password update failed', str(error), parent=dialog)

        def change_role():
            account = selected_account()
            if not account:
                return
            role = simpledialog.askstring(
                'Change role',
                'Enter admin or user:',
                initialvalue=account['role'],
                parent=dialog,
            )
            if role is None:
                return
            role = role.strip().lower()
            if role not in {'admin', 'user'}:
                messagebox.showerror('Invalid role', 'Role must be admin or user.', parent=dialog)
                return
            try:
                self._request('PATCH', f"/v1/owner/licenses/{license_record['id']}/users/{account['id']}", {
                    'role': role,
                })
                refresh_accounts()
            except (requests.RequestException, RuntimeError, ValueError) as error:
                messagebox.showerror('Role update failed', str(error), parent=dialog)

        def toggle_account():
            account = selected_account()
            if not account:
                return
            try:
                self._request('PATCH', f"/v1/owner/licenses/{license_record['id']}/users/{account['id']}", {
                    'is_active': not account['is_active'],
                })
                refresh_accounts()
                self.refresh()
            except (requests.RequestException, RuntimeError, ValueError) as error:
                messagebox.showerror('Account update failed', str(error), parent=dialog)

        def delete_account():
            account = selected_account()
            if not account or not messagebox.askyesno(
                'Delete account', f"Permanently delete {account['username']}?", parent=dialog
            ):
                return
            try:
                self._request('DELETE', f"/v1/owner/licenses/{license_record['id']}/users/{account['id']}")
                refresh_accounts()
                self.refresh()
            except (requests.RequestException, RuntimeError, ValueError) as error:
                messagebox.showerror('Account deletion failed', str(error), parent=dialog)

        buttons = ttk.Frame(frame)
        buttons.pack(fill='x', pady=(10, 0))
        ttk.Button(buttons, text='Add account', command=add_account).pack(side='left')
        ttk.Button(buttons, text='Change role', command=change_role).pack(side='left', padx=6)
        ttk.Button(buttons, text='Set password', command=reset_password).pack(side='left', padx=6)
        ttk.Button(buttons, text='Enable / disable', command=toggle_account).pack(side='left', padx=6)
        ttk.Button(buttons, text='Delete', command=delete_account).pack(side='left', padx=6)
        ttk.Button(buttons, text='Close', command=dialog.destroy).pack(side='right')
        try:
            refresh_accounts()
        except (requests.RequestException, RuntimeError, ValueError, KeyError) as error:
            messagebox.showerror('Account list failed', str(error), parent=dialog)


def main():
    instance_mutex = None
    if os.name == 'nt':
        instance_mutex = ctypes.windll.kernel32.CreateMutexW(None, False, 'Local\\KhataDeskLicenseManager')
        if ctypes.windll.kernel32.GetLastError() == 183:
            ctypes.windll.user32.MessageBoxW(
                0,
                'Khata Desk License Manager is already open. Use the existing window.',
                'Khata Desk License Manager',
                0x40,
            )
            return
    root = tk.Tk()
    root._instance_mutex = instance_mutex
    LicenseManager(root)
    root.mainloop()


if __name__ == '__main__':
    main()