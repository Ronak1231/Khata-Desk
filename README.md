# Khata Desk (TallyPrime Inspired Accounting ERP)

Khata Desk is a professional, fully-functional Python-based Accounting and Inventory Management ERP. Inspired by the strict accounting workflows and information density of TallyPrime, this application is designed for speed, accuracy, and professional financial reporting.

## 🚀 Key Features

*   **Double-Entry Accounting System:** Strict ledger and voucher-based accounting logic. Every transaction correctly impacts the general ledger.
*   **Inventory & Stock Management:** Track stock items, groups, units of measure, and warehouse movements. Averages costing dynamically based on purchase logic.
*   **Intelligent GST Tax Engine:** Auto-calculates CGST, SGST, and IGST based on the company's and customer's state codes.
*   **Professional PDF Invoicing:** Generates high-quality, Tally-style tax invoices with your company logo, bank details, itemized tax breakdowns, and amounts in words (Indian numbering system).
*   **Dynamic Financial Reports:**
    *   Trial Balance
    *   Profit & Loss Account
    *   Stock Summary
    *   Day Book
*   **Customer-Specific Pricing:** Define custom price lists for specific customers. The invoice engine automatically fetches the custom rate for that customer.
*   **Record Editing:** Company users can edit customer and product details after creation. Company administrators can edit posted sales invoices; invoice edits recalculate GST and replace the invoice's accounting and stock entries.
*   **Admin Control Panel:** Manage user accounts, grant admin privileges, and securely toggle active user statuses.
*   **Redesigned UI (v2):** Sidebar workspace layout, Ctrl+K command palette, light/dark mode, compact density, and per-company accent palettes, sidebar and background colours (live preview in Settings → Appearance). Motion is built with GSAP + Lenis smooth scroll, with vanilla ports of React Bits effects (SplitText, CountUp, SpotlightCard, Magnet, Aurora, ClickSpark). Everything switches off with the *animations* setting or the OS reduced-motion preference. Assets live in `app/static/` (`css/khata.css`, `js/khata.js`, `vendor/`).
*   **Interactive Dashboard and Period Reports:** Filter dashboard, vouchers, and financial reports by financial year and date range. Dashboard metrics link to their underlying views, with an interactive monthly sales trend.
*   **Worldwide Phone Codes:** Customer, supplier, and organization phone fields include country calling-code selectors.

## 🛠️ Technology Stack

*   **Backend:** Python 3, Flask, Flask-Login, Flask-SQLAlchemy
*   **Database:** SQLite (Default - via SQLAlchemy, easily portable to PostgreSQL/MySQL)
*   **PDF Generation:** ReportLab
*   **Frontend:** HTML5, CSS3, JavaScript, Bootstrap 5

## ⚙️ Installation & Setup

1. **Clone the repository:**
   ```bash
   git clone https://github.com/Ronak1231/Tally_prime.git
   cd Tally_prime
   ```

2. **Create and activate a virtual environment:**
   ```bash
   python -m venv venv
   
   # On Windows:
   venv\Scripts\activate
   # On macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies:**
   ```bash
   pip install -r requirements.txt
   ```

4. **Run the Application:**
   ```bash
   python run.py
   ```
   *For source development, this starts a local SQLite development database. The packaged Windows app and production service use the cloud deployment instead.*

5. **Access the Application:**
   The packaged Windows executable opens the hosted Khata Desk in its own desktop window; accounting records are not stored in that executable or on the PC. For source development, run `python run.py` and open `http://127.0.0.1:5000` in a browser.

## 🧪 Free Demo Deployment (Neon + Render)

The app's `render.yaml` sets `APP_MODE=demo`. Visitors sign in with the demo admin ID `admin` and password `Admin@123`; no signup, activation, Google login, or license-service API key is needed. Each browser gets its own workspace. Demo sessions expire after 24 hours and their database records are purged during subsequent site requests. When the site is idle, expired rows may remain stored until the next request, but expired workspaces cannot be used.

1. Create a Neon **Free** PostgreSQL project and copy its pooled connection string. Treat it as a secret.
2. Push this repository to a Git provider. In Render, choose **New → Web Service** and connect the repository; a Blueprint is not required.
3. Configure the service manually:
   - Runtime: **Python 3**
   - Build command: `pip install -r requirements.txt`
   - Start command: `gunicorn run:app --bind 0.0.0.0:$PORT`
   - Instance type: **Free**
   - Health check path: `/health`
4. Add these environment variables in the Web Service settings:
   - `DATABASE_URL`: the Neon pooled connection string
   - `SECRET_KEY`: a private random value (for example, generate one locally with `python -c "import secrets; print(secrets.token_hex(32))"`)
   - `APP_ENV`: `production`
   - `APP_MODE`: `demo`
5. Deploy and wait for the service health check. Visit the generated `https://<service-name>.onrender.com/auth/login` URL and sign in with the demo credentials shown on the page. `/health` should return `{"status":"ok"}`.

No separate Vercel frontend is needed for this Flask server-rendered app. Deploying a Vercel frontend would mean building and maintaining a separate frontend/API integration. Neon and Render free plans have usage limits, and Render free services can sleep when idle; this setup is a no-cost demo, not an uptime or capacity guarantee. Do not commit the Neon URL or add a paid plan if you intend to stay on free tiers.

### Licensed Cloud Deployment (Optional)

The account/license API and Google OAuth code remain available for the licensed deployment flow, but are not part of the default demo blueprint. To use that flow, set the web app to `APP_MODE=cloud`, deploy `license_api.wsgi:app` as a separate Render service, and configure its `DATABASE_URL`, `LICENSE_API_SECRET`, `OWNER_EMAIL`, `APP_URL`, and Google OAuth credentials. The app service needs the same Neon database, a persistent `SECRET_KEY`, `LICENSE_API_URL`, and `CLOUD_APP_URL`. Google OAuth redirect URLs must point to the deployed license API. Never expose or commit these values.

Cloud accounting records, company workspaces, users, licenses, and activations are stored in PostgreSQL. Each license is isolated to its own company workspace. The Windows executable runs its own local Flask app and stores accounting data in a private SQLite database on that PC by default. A local-installation admin can optionally configure and select shared PostgreSQL data sources in the app's **Connections** tab. Changing sources does not merge or copy data.

### Create and Activate Licenses

1. Build on Windows 10/11 64-bit with Inno Setup 6 installed:
   ```powershell
   .\build_windows.ps1
   ```
   This creates the customer installer `dist\KhataDeskSetup.exe`, the local desktop app `dist\Khata Desk\Khata Desk.exe`, and the separate platform-admin console `dist\Khata Desk License Manager.exe`. The platform-admin console opens a browser for Google sign-in and returns to its local window. Use `-SkipInstaller` to build the executable apps without the installer.
2. The Google account configured as `OWNER_EMAIL` is the platform administrator. It manages licenses and accounts but cannot access company accounting books. In the License Manager, choose an edition when creating a license:
   - **Cloud:** active user-seat limit only; there is no PC activation cap. The first account is created after license activation, then its administrator can provision users or other administrators. Provisioned users sign in with their own credentials without entering the license key on each PC.
   - **Local:** active user-seat and activated-PC limits. Each license key has its own company/license ID; first-administrator setup and company data are scoped to that ID. Activate each new license on a PC once; the activation and license key are saved under the current Windows user profile so reopening the app does not ask for the key again. The first administrator must change the initial password immediately after signing in. If the app reports that the PC is not activated, choose the activation link on the login page and enter the intended license key.
   - **Web and phone sign-in:** the hosted web app opens on the sign-in screen, while the Android/mobile client requires device activation before sign-in. After activation, the first administrator creates the company users; later users do not receive public self-registration.
   Copy the generated key to the customer. Newly generated keys can be viewed later from the License Manager. Older keys created before recoverable encrypted storage cannot be retrieved; the manager offers to replace them with a new key.
3. For a Local license, each PC initially keeps separate books. To share a database, sign in as a company admin in the local executable, open **Connections**, add a PostgreSQL URL, and let the app test it. Select the source and restart the app. Configure the same PostgreSQL source on each PC that should share those books. Existing SQLite records are not copied automatically. Never share a database URL or commit it to source control.
4. Company admins can view their company's work, manage users and administrators, reset passwords, disable accounts, or delete accounts, subject to the license's active user limit. The admin-only **Settings** page separates organization details, appearance, product dropdowns, custom fields, and PDF design into tabs. Company settings support an organization logo and digital signature; both are stored per company and proportionally aligned in invoice PDFs. The PDF tab controls section order, margins, heading, footer, alignment, and accent color. In product dropdowns, admins can add company-specific units of measure and stock groups. Admins can define up to 30 company-scoped custom fields for customers, products, and sales invoices, using text, number, date, or dropdown inputs; they choose whether each field appears on the invoice PDF. Customer masters include contact person, GSTIN/PAN, phone and mobile, email, billing and shipping addresses, city, state, country, PIN/ZIP, and credit terms. New demo records use clearly fictional sample details. Standard users cannot change company settings or field definitions, see company-wide reports, or manage accounts. Cloud company data is shared across PCs; Local SQLite data is not unless a shared PostgreSQL source is selected.

Google sign-in verifies control of the Google account. Password-based account creation does not verify email ownership; share temporary passwords securely. A Local device activation can be released from the platform-admin console if a PC is replaced. The license API must be reachable for account sign-in and license checks, even when accounting records are stored locally. Inno Setup 6.7.3 identifies its free license as non-commercial; use it only for internal/non-commercial distribution unless you have appropriate commercial rights.

## 📖 Application Workflow

1. **Masters (Parties & Products):** Start by creating Customers, Suppliers, and Stock Items under the "Parties" and "Products" tabs. Any signed-in company user can edit customer and product details from their list pages.
2. **Pricing Rules:** Navigate to a Customer's profile and click "Pricing" to set up custom rates for specific products.
3. **Vouchers:** Go to "Vouchers & Invoices" to record a transaction (e.g., Sales Invoice). The system will automatically fetch pricing and calculate GST.
4. **Download Invoice:** Once a sales voucher is posted, you can download the professional PDF invoice.
   Company administrators can also edit a posted sales invoice from its detail page. The app updates its totals, journal lines, tax, and stock movements together.
5. **Reports:** Check the Day Book, Trial Balance, or Profit & Loss to see the transaction's immediate financial impact.

## 📄 License
This project is proprietary and built for internal use.
