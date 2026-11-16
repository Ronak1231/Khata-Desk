"""
Android License Activation API — /api/android/*

This blueprint provides endpoints that the Khata Desk Android app calls
on first install to activate the license on the device.

On first launch the Android app:
  1. Shows a native License Activation screen.
  2. Collects the license key and a SHA-256 device fingerprint.
  3. POSTs to /api/android/activate (this blueprint).
  4. On success the app stores ACTIVATED=true in SharedPreferences —
     the license screen is never shown again on that device.
"""

import re

from flask import Blueprint, jsonify, request

from app.services.license_client import LicenseServiceError, activate as license_activate

android_bp = Blueprint('android', __name__, url_prefix='/api/android')


# ---------------------------------------------------------------------------
# POST /api/android/activate
# ---------------------------------------------------------------------------
# Expected JSON body:
#   {
#     "license_key":  "XXXX-XXXX-XXXX-XXXX",  # required
#     "fingerprint":  "<64-char hex SHA-256>",  # required — unique device ID
#     "label":        "Samsung Galaxy S22"       # optional — human-readable label
#   }
#
# On success → 200:
#   { "status": "activated", "message": "...", "edition": "cloud" }
#
# On failure → 4xx:
#   { "error": "<human-readable message>" }
# ---------------------------------------------------------------------------

@android_bp.post('/activate')
def activate():
    data = request.get_json(silent=True) or {}

    # ── Input validation ────────────────────────────────────────────────────
    license_key = (data.get('license_key') or '').strip()
    fingerprint = (data.get('fingerprint') or '').strip().lower()
    label       = (data.get('label') or 'Android Phone').strip()[:120]

    if not license_key:
        return jsonify(error='license_key is required.'), 400

    if not fingerprint or len(fingerprint) != 64 or not re.fullmatch(r'[0-9a-f]{64}', fingerprint):
        return jsonify(error='fingerprint must be a 64-character hex SHA-256 string.'), 400

    # ── Call the License API via existing client helper ─────────────────────
    # license_client.activate() → POST /v1/activate  on the license server
    try:
        result = license_activate(
            value=license_key,
            fingerprint=fingerprint,
            label=label,
        )
        return jsonify(
            status='activated',
            message='License activated successfully on this device.',
            edition=result.get('edition', 'cloud'),
            license_name=result.get('license_name', ''),
        ), 200

    except LicenseServiceError as exc:
        status = exc.status_code or 400
        msg = str(exc)
        # Map common server messages to user-friendly Android copy
        m = msg.lower()
        if 'expired' in m:
            friendly = 'Your license has expired. Please renew it to continue.'
        elif 'device limit' in m or 'max_device' in m:
            friendly = 'Maximum devices reached for this license. Remove an old device from your account or upgrade your plan.'
        elif 'invalid' in m or 'not found' in m or 'wrong' in m:
            friendly = 'Invalid license key. Please check and try again.'
        elif 'revoked' in m or 'inactive' in m or 'disabled' in m:
            friendly = 'This license or device activation has been deactivated. Please contact support.'
        elif 'edition' in m:
            friendly = msg  # Edition mismatch: pass through as-is
        else:
            friendly = msg
        return jsonify(error=friendly), min(status, 422)

    except Exception as exc:
        return jsonify(error=f'Server error: {exc}'), 503


# ---------------------------------------------------------------------------
# POST /api/android/check
# ---------------------------------------------------------------------------
# Optional endpoint the Android app can call on launch to confirm the device
# is still registered (e.g. after license revocation by the owner).
# If this returns 403, the app should clear SharedPreferences and re-show
# the activation screen.
#
# Body: { "license_key": "...", "fingerprint": "..." }
# ---------------------------------------------------------------------------

@android_bp.post('/check')
def check():
    data = request.get_json(silent=True) or {}
    license_key = (data.get('license_key') or '').strip()
    fingerprint = (data.get('fingerprint') or '').strip().lower()

    if not license_key or not fingerprint:
        return jsonify(error='license_key and fingerprint are required.'), 400

    try:
        license_activate(
            value=license_key,
            fingerprint=fingerprint,
            label='Android Phone',
        )
        return jsonify(valid=True), 200
    except LicenseServiceError as exc:
        return jsonify(valid=False, error=str(exc)), 403
    except Exception as exc:
        return jsonify(valid=False, error=str(exc)), 503
