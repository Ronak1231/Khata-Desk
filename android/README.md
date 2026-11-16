# Khata Desk — Free Android Mobile Application

This directory contains the complete, production-ready native Android Studio project for **Khata Desk** (TallyPrime inspired Accounting ERP).

It connects directly to your free Render/Cloud instance (or local network IP), integrates full mobile navigation, supports offline caching, and compiles into both an installable **APK** and a Google Play Store **Android App Bundle (.aab)** completely for free.

---

## 📱 Features Included

* **Native Look & Feel:** Material Design 3 day/night theme, smooth top progress bar, and mobile bottom navigation bar.
* **Pull-to-Refresh:** Pull down anytime on any screen to reload live accounting data.
* **Smart Back Button:** Navigates back through pages in the app; double-tap back within 2 seconds to exit.
* **PDF Tax Invoice Downloads:** Invoices automatically download to Android's `Downloads` folder using Android `DownloadManager` with notification status.
* **Logo & Signature Uploads:** Native file chooser integration (`WebChromeClient`) allows selecting company logos and digital signature files directly from phone storage or gallery.
* **Offline & Server Reconnecting Screen:** If internet is interrupted or the free cloud server is waking up, shows a friendly reconnection screen with a **Retry Connection** button.
* **Configurable Server Address:** Tap **Change Server URL** on the error screen to point the app to any custom URL or local Wi-Fi IP address without modifying code.
* **Free Server Wake-Up:** Initial license activation allows up to two minutes for the license API to wake on a free host and displays a message while connecting.

---

## 🚀 How to Build the App (100% Free)

You have **two free ways** to build the APK and Google Play bundle:

### Option A: 1-Click Free Cloud Build with GitHub Actions (Recommended — No Setup Needed!)

You don't even need to install Android Studio or Java on your PC:
1. Push this project to your GitHub repository:
   ```bash
   git add .
   git commit -m "Add Android mobile application"
   git push origin main
   ```
2. On GitHub, click the **Actions** tab.
3. Select **Build Android App (APK & AAB)** and click **Run workflow**.
4. GitHub will automatically compile the project using free cloud runners.
5. In 2–3 minutes, download the artifacts directly from the workflow run:
   * **`KhataDesk-Debug-APK`**: Contains `KhataDesk-v1.0.0-debug.apk` (send it to your phone via USB, WhatsApp, or Google Drive and install immediately).
   * **`KhataDesk-GooglePlay-AAB`**: Contains `KhataDesk-v1.0.0-release.aab` (ready to upload to the Google Play Console).

---

### Option B: Build Locally Using Free Android Studio

1. Download and install the free [Android Studio](https://developer.android.com/studio).
2. Open Android Studio, click **File -> Open...**, and select the `android` folder in this repository.
3. Wait for Gradle sync to complete.
4. **To test on an Android phone or emulator:**
   * Plug your Android phone into your PC via USB and enable **USB Debugging** (in Developer Options).
   * Click the green **Run (Play)** button in Android Studio.
5. **To generate the APK / AAB manually:**
   * In the top menu, go to **Build -> Build Bundle(s) / APK(s) -> Build APK(s)** or **Generate Signed Bundle / APK**.

---

## 🛒 Publishing to the Google Play Store (Step-by-Step)

1. **Google Play Console:** Sign in to [Google Play Console](https://play.google.com/console). *(Google charges a one-time $25 registration fee for a developer account; all builds, tools, and updates are 100% free forever).*
2. **Create New App:**
   * App name: `Khata Desk - Accounting ERP`
   * Default language: English
   * App or game: App
   * Free or paid: Free
3. **Upload the Bundle (.aab):**
   * Go to **Release -> Production** (or **Internal testing**).
   * Click **Create new release**.
   * Upload `KhataDesk-v1.0.0-release.aab` (built from GitHub Actions or Android Studio).
4. **Store Listing Assets:**
   * **App icon:** 512x512 PNG (use `assets/logo-exact-512.png` or `Icons/app-icon-512.png`).
   * **Feature graphic:** 1024x500 PNG.
   * **Screenshots:** Take 3–4 screenshots of your phone running the app (Dashboard, Invoices, Stock Summary).
5. **Submit for Review:**
   * Fill out the standard content rating and privacy questionnaires.
   * Click **Submit for review**. Google typically reviews and publishes your app to the Play Store within 1–3 business days!

---

## ⚙️ Changing the Default Server URL

To change the default server URL permanently in code:
* Open `android/app/src/main/res/values/strings.xml` and update:
  ```xml
  <string name="default_server_url">https://your-custom-app.onrender.com</string>
  ```
