package com.khatadesk.app;

import android.annotation.SuppressLint;
import android.content.Intent;
import android.content.SharedPreferences;
import android.os.AsyncTask;
import android.os.Build;
import android.os.Bundle;
import android.provider.Settings;
import android.text.TextUtils;
import android.view.View;
import android.view.inputmethod.EditorInfo;
import android.widget.Button;
import android.widget.EditText;
import android.widget.LinearLayout;
import android.widget.ProgressBar;
import android.widget.TextView;
import android.widget.Toast;

import androidx.appcompat.app.AppCompatActivity;

import org.json.JSONObject;

import java.io.OutputStream;
import java.net.HttpURLConnection;
import java.net.URL;
import java.nio.charset.StandardCharsets;
import java.security.MessageDigest;

/**
 * LicenseActivity — shown ONLY on first install.
 *
 * Flow:
 *  1. User enters their License Key.
 *  2. We generate a stable device fingerprint (SHA-256 of ANDROID_ID + model).
 *  3. We POST {license_key, fingerprint, label} to the Khata Desk server's
 *     /api/android/activate endpoint.
 *  4. On success, we store ACTIVATED=true + the license key in SharedPreferences
 *     so this screen never appears again on this device.
 *  5. Launch MainActivity (which loads the web app).
 */
public class LicenseActivity extends AppCompatActivity {

    // SharedPreference keys (same file used by MainActivity)
    static final String PREFS_NAME       = "KhataDeskPrefs";
    static final String KEY_ACTIVATED    = "license_activated";
    static final String KEY_LICENSE_KEY  = "license_key";
    static final String KEY_FINGERPRINT  = "device_fingerprint";
    static final String KEY_SERVER_URL   = "server_url";

    private EditText    etLicenseKey;
    private Button      btnActivate;
    private ProgressBar progressBar;
    private TextView    tvStatus;
    private LinearLayout layoutForm;

    private SharedPreferences prefs;

    @Override
    protected void onCreate(Bundle savedInstanceState) {
        super.onCreate(savedInstanceState);
        setContentView(R.layout.activity_license);

        prefs = getSharedPreferences(PREFS_NAME, MODE_PRIVATE);

        // If already activated on this device → go straight to the app
        if (prefs.getBoolean(KEY_ACTIVATED, false)) {
            launchMain();
            return;
        }

        initViews();
    }

    private void initViews() {
        layoutForm   = findViewById(R.id.layoutForm);
        etLicenseKey = findViewById(R.id.etLicenseKey);
        btnActivate  = findViewById(R.id.btnActivate);
        progressBar  = findViewById(R.id.progressBar);
        tvStatus     = findViewById(R.id.tvStatus);

        // Allow "Done" key on keyboard to trigger activation
        etLicenseKey.setOnEditorActionListener((v, actionId, event) -> {
            if (actionId == EditorInfo.IME_ACTION_DONE) {
                attemptActivation();
                return true;
            }
            return false;
        });

        btnActivate.setOnClickListener(v -> attemptActivation());
    }

    private void attemptActivation() {
        String key = etLicenseKey.getText().toString().trim();
        if (TextUtils.isEmpty(key)) {
            etLicenseKey.setError("Please enter your License Key");
            etLicenseKey.requestFocus();
            return;
        }

        String serverUrl = prefs.getString(KEY_SERVER_URL, getString(R.string.default_server_url));
        String activateUrl = serverUrl.replaceAll("/$", "") + "/api/android/activate";
        String fingerprint = getDeviceFingerprint();
        String label = Build.MANUFACTURER + " " + Build.MODEL;

        setLoading(true);
        new ActivationTask(key, fingerprint, label, activateUrl).execute();
    }

    // -------------------------------------------------------------------------
    // Stable device fingerprint: SHA-256(ANDROID_ID + model)
    // -------------------------------------------------------------------------
    @SuppressLint("HardwareIds")
    private String getDeviceFingerprint() {
        // Check if we already computed and stored it
        String saved = prefs.getString(KEY_FINGERPRINT, null);
        if (saved != null) return saved;

        String androidId = Settings.Secure.getString(getContentResolver(), Settings.Secure.ANDROID_ID);
        String raw = androidId + "|" + Build.MODEL + "|" + Build.MANUFACTURER;
        try {
            MessageDigest digest = MessageDigest.getInstance("SHA-256");
            byte[] hash = digest.digest(raw.getBytes(StandardCharsets.UTF_8));
            StringBuilder sb = new StringBuilder();
            for (byte b : hash) sb.append(String.format("%02x", b));
            String fingerprint = sb.toString();
            prefs.edit().putString(KEY_FINGERPRINT, fingerprint).apply();
            return fingerprint;
        } catch (Exception e) {
            // Fallback — use raw android ID
            prefs.edit().putString(KEY_FINGERPRINT, androidId).apply();
            return androidId;
        }
    }

    // -------------------------------------------------------------------------
    // Background HTTP task — calls server to activate the license on this device
    // -------------------------------------------------------------------------
    @SuppressWarnings("deprecation")
    private class ActivationTask extends AsyncTask<Void, Void, ActivationResult> {
        private final String licenseKey;
        private final String fingerprint;
        private final String label;
        private final String activateUrl;

        ActivationTask(String licenseKey, String fingerprint, String label, String activateUrl) {
            this.licenseKey   = licenseKey;
            this.fingerprint  = fingerprint;
            this.label        = label;
            this.activateUrl  = activateUrl;
        }

        @Override
        protected ActivationResult doInBackground(Void... voids) {
            try {
                JSONObject body = new JSONObject();
                body.put("license_key", licenseKey);
                body.put("fingerprint", fingerprint);
                body.put("label", label);

                byte[] postData = body.toString().getBytes(StandardCharsets.UTF_8);

                URL url = new URL(activateUrl);
                HttpURLConnection conn = (HttpURLConnection) url.openConnection();
                conn.setRequestMethod("POST");
                conn.setRequestProperty("Content-Type", "application/json");
                conn.setRequestProperty("Accept", "application/json");
                conn.setConnectTimeout(15_000);
                conn.setReadTimeout(120_000);
                conn.setDoOutput(true);

                try (OutputStream os = conn.getOutputStream()) {
                    os.write(postData);
                }

                int code = conn.getResponseCode();
                java.io.InputStream stream = (code >= 200 && code < 300)
                        ? conn.getInputStream()
                        : conn.getErrorStream();

                String responseBody = "";
                if (stream != null) {
                    java.util.Scanner scanner = new java.util.Scanner(stream, "UTF-8");
                    responseBody = scanner.useDelimiter("\\A").hasNext() ? scanner.next() : "";
                    scanner.close();
                }

                JSONObject resp = new JSONObject(responseBody);
                if (code == 200 || code == 201) {
                    return ActivationResult.success(resp.optString("message", "License activated!"));
                } else {
                    String msg = resp.optString("error",
                            resp.optString("message", "Activation failed (HTTP " + code + ")"));
                    return ActivationResult.failure(msg);
                }
            } catch (java.net.UnknownHostException e) {
                return ActivationResult.failure(
                        "Cannot reach the server. Please check your internet connection.");
            } catch (java.net.SocketTimeoutException e) {
                return ActivationResult.failure(
                        "Connection timed out. The server may be starting up — please retry in a minute.");
            } catch (Exception e) {
                return ActivationResult.failure("Error: " + e.getMessage());
            }
        }

        @Override
        protected void onPostExecute(ActivationResult result) {
            setLoading(false);
            if (result.success) {
                // Store activation state permanently on this device
                prefs.edit()
                        .putBoolean(KEY_ACTIVATED, true)
                        .putString(KEY_LICENSE_KEY, licenseKey)
                        .apply();

                Toast.makeText(LicenseActivity.this,
                        "✓ " + result.message, Toast.LENGTH_LONG).show();
                launchMain();
            } else {
                tvStatus.setVisibility(View.VISIBLE);
                tvStatus.setText("✗ " + result.message);
            }
        }
    }

    private static class ActivationResult {
        final boolean success;
        final String message;

        ActivationResult(boolean success, String message) {
            this.success = success;
            this.message = message;
        }

        static ActivationResult success(String msg) { return new ActivationResult(true, msg);  }
        static ActivationResult failure(String msg) { return new ActivationResult(false, msg); }
    }

    private void setLoading(boolean loading) {
        progressBar.setVisibility(loading ? View.VISIBLE : View.GONE);
        btnActivate.setEnabled(!loading);
        etLicenseKey.setEnabled(!loading);
        tvStatus.setVisibility(loading ? View.VISIBLE : View.GONE);
        if (loading) {
            tvStatus.setText(R.string.license_connecting);
        }
    }

    private void launchMain() {
        Intent intent = new Intent(this, MainActivity.class);
        intent.setFlags(Intent.FLAG_ACTIVITY_NEW_TASK | Intent.FLAG_ACTIVITY_CLEAR_TASK);
        startActivity(intent);
        finish();
    }
}
