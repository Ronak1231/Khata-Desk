# Professional Accounting ERP UI/UX Design System

## TallyPrime-Inspired, Original Visual Design Specification

**Document Type:** UI/UX + Design System + Frontend Implementation Specification  
**Target Product:** Professional Python Accounting / ERP Application  
**Design Goal:** Create a polished, fast, trustworthy desktop accounting application inspired by the efficiency of modern accounting software, while maintaining an original visual identity.

---

# 1. Design Vision

The application must feel:

- Professional
- Reliable
- Financially trustworthy
- Fast
- Modern
- Information-dense without feeling cluttered
- Keyboard-friendly
- Easy for accountants to learn
- Appropriate for daily business operations
- Consistent across accounting, inventory, taxation and reporting modules

The product must **not** look like a generic CRUD dashboard.

The visual language should combine:

1. Enterprise finance software
2. Modern SaaS design
3. Desktop accounting workflow efficiency
4. Clear data hierarchy
5. Keyboard-first operation
6. High information density
7. Strong visual feedback

The design must be original. Do not copy proprietary TallyPrime assets, logos, exact screens, icons, or branding.

---

# 2. Core UX Principles

## 2.1 Speed First

Accountants may enter hundreds of transactions per day.

Every common workflow must minimize:

- Mouse movement
- Unnecessary dialogs
- Repeated data entry
- Navigation depth
- Confirmation steps

Common operations should be reachable using keyboard shortcuts.

## 2.2 Information Hierarchy

Every screen must clearly distinguish:

### Primary
The main action or information.

### Secondary
Supporting information.

### Tertiary
Metadata, descriptions and less important information.

Example:

```text
Invoice No. INV-2026-00124
Customer: ABC Enterprises
Amount: ₹84,500
Status: Pending
```

The invoice number and amount should have greater visual emphasis than secondary metadata.

## 2.3 Financial Trust

Financial software must visually communicate accuracy.

Use:

- Clean alignment
- Consistent decimal formatting
- Strong table headers
- Clear totals
- Distinct debit/credit presentation
- Clear tax breakdowns
- Explicit validation messages
- Visible save status
- Audit indicators

Avoid:

- Excessive animations
- Decorative gradients
- Excessive rounded cards
- Huge dashboard illustrations
- Unnecessary visual effects

---

# 3. Brand Personality

| Attribute | Visual Treatment |
|---|---|
| Trust | Navy / blue |
| Accuracy | Strong alignment |
| Growth | Green |
| Attention | Amber |
| Error | Red |
| Modernity | Clean typography |
| Efficiency | Compact controls |
| Intelligence | Subtle AI accent |
| Stability | Consistent layout |

---

# 4. Professional Color System

## 4.1 Primary Palette

```text
Primary Navy       #172554
Primary Blue       #2563EB
Blue Hover         #1D4ED8
Blue Light         #DBEAFE
Blue Pale          #EFF6FF
```

Use **Primary Blue** for main interactive actions.

Use **Primary Navy** for navigation, headers and important enterprise UI areas.

---

## 4.2 Success

```text
Success            #16A34A
Success Hover      #15803D
Success Light      #DCFCE7
Success Text       #166534
```

Use for:

- Posted
- Paid
- Approved
- Completed
- Successful synchronization
- Valid transaction

---

## 4.3 Warning

```text
Warning            #D97706
Warning Hover      #B45309
Warning Light      #FEF3C7
Warning Text       #92400E
```

Use for:

- Pending approval
- Low stock
- Due soon
- Validation warnings
- Tax exceptions

---

## 4.4 Error

```text
Error              #DC2626
Error Hover        #B91C1C
Error Light        #FEE2E2
Error Text         #991B1B
```

Use for:

- Failed transaction
- Invalid input
- API failure
- Authentication failure
- Critical validation

---

## 4.5 Information

```text
Info               #0284C7
Info Light         #E0F2FE
Info Text          #075985
```

---

## 4.6 Neutral Palette

```text
Background         #F8FAFC
Surface            #FFFFFF
Surface Secondary  #F1F5F9
Surface Tertiary   #E2E8F0

Text Primary       #0F172A
Text Secondary     #475569
Text Muted         #64748B
Text Disabled      #94A3B8

Border             #E2E8F0
Border Strong      #CBD5E1

Black              #020617
White              #FFFFFF
```

---

# 5. Financial Color Rules

Do not rely only on color to communicate financial meaning.

Use labels/icons as well.

### Positive / Credit / Profit

```text
#16A34A
```

### Negative / Debit / Loss

```text
#DC2626
```

### Neutral Amount

```text
#0F172A
```

### Pending

```text
#D97706
```

Always combine color with text:

```text
✓ Paid
● Pending
! Overdue
✕ Failed
```

---

# 6. AI Accent

AI functionality should have a distinct but restrained visual identity.

```text
AI Primary        #7C3AED
AI Light          #F3E8FF
AI Border         #DDD6FE
```

Use for:

- AI assistant
- Smart suggestions
- OCR
- Anomaly detection
- AI-generated insights
- Natural-language reporting

Do not make the entire application purple.

AI should feel like an integrated capability rather than the application's primary branding.

---

# 7. Typography

Preferred font:

```text
Inter
```

Fallback:

```text
Segoe UI
Arial
sans-serif
```

For a native Windows application, Segoe UI is acceptable.

## Typography Scale

```text
Display        28px / 36px / 700
H1             24px / 32px / 700
H2             20px / 28px / 700
H3             17px / 24px / 600

Body Large     15px / 22px / 400
Body           14px / 20px / 400
Body Small     13px / 18px / 400

Label          13px / 18px / 500
Caption        12px / 16px / 400

Table Header   12px / 16px / 600
Table Body     13px / 20px / 400
```

## Font Weight

```text
400 = Regular
500 = Medium
600 = Semibold
700 = Bold
```

Do not overuse bold.

## Number Typography

Financial numbers must use:

- Tabular numerals
- Right alignment
- Consistent decimal precision

Example:

```text
₹          15,250.00
₹       1,25,000.00
₹      12,50,000.00
```

Recommended:

```text
font-variant-numeric: tabular-nums;
```

---

# 8. Spacing System

Use a 4px base spacing system.

```text
4px
8px
12px
16px
20px
24px
32px
40px
48px
64px
```

Common usage:

```text
Input padding:       8px 12px
Card padding:        16px
Section spacing:     24px
Page padding:        24px
Large section:       32px
```

---

# 9. Border Radius

Use restrained rounding.

```text
Small controls      6px
Inputs              6px
Buttons             6px
Cards               10px
Dialogs             12px
Large containers     14px
```

Do not use excessive rounded/pill interfaces for normal controls.

Pills should primarily represent status, tags and categories.

---

# 10. Shadows

Use subtle shadows only.

```text
Small:
0 1px 2px rgba(15, 23, 42, 0.05)

Card:
0 2px 8px rgba(15, 23, 42, 0.06)

Modal:
0 12px 32px rgba(15, 23, 42, 0.16)
```

Avoid heavy shadows.

---

# 11. Application Shell

Use this overall structure:

```text
┌─────────────────────────────────────────────────────────────┐
│ Logo / Company     Global Search       Notifications Profile│
├──────────────┬──────────────────────────────────────────────┤
│              │ Breadcrumb / Context                         │
│ Navigation   ├──────────────────────────────────────────────┤
│              │                                              │
│ Dashboard    │              Main Content                    │
│ Accounting   │                                              │
│ Inventory    │                                              │
│ Sales        │                                              │
│ Purchases    │                                              │
│ Banking      │                                              │
│ GST          │                                              │
│ Payroll      │                                              │
│ Reports      │                                              │
│ Masters      │                                              │
│ Settings     │                                              │
│              │                                              │
├──────────────┤                                              │
│ Company      │                                              │
│ FY 2026-27   │                                              │
└──────────────┴──────────────────────────────────────────────┘
```

---

# 12. Sidebar

Width:

```text
Expanded: 240px
Collapsed: 68px
```

Background:

```text
#172554
```

Navigation text:

```text
#CBD5E1
```

Active item:

```text
Background: #2563EB
Text: #FFFFFF
```

Hover:

```text
Background: rgba(255,255,255,0.08)
```

Structure:

```text
Dashboard

BUSINESS
  Sales
  Purchases
  Inventory
  Banking

ACCOUNTING
  Vouchers
  Ledgers
  Chart of Accounts
  Cost Centres

TAX
  GST
  TDS / TCS

REPORTS
  Financial Reports
  Inventory Reports
  Tax Reports
  Management Reports

MANAGEMENT
  Payroll
  Fixed Assets
  Expenses

SYSTEM
  Masters
  Users & Permissions
  Settings
```

---

# 13. Top Bar

Height:

```text
64px
```

Contains:

```text
Company / Workspace
Financial Year
Global Search
Quick Create
Notifications
Help
Profile
```

Company and financial year must always be visible.

Example:

```text
ABC Enterprises
FY 2026–27
```

---

# 14. Global Search

Shortcut:

```text
Ctrl + K
```

Search:

- Ledgers
- Customers
- Vendors
- Invoices
- Vouchers
- Stock items
- Reports
- Settings
- Actions

Example:

```text
Search anything...

> Create Sales Invoice
> ABC Enterprises
> Ledger: HDFC Bank
> GST Summary
> Purchase Register
```

Support keyboard navigation.

---

# 15. Dashboard

The dashboard must not become a collection of meaningless cards.

Recommended:

```text
Good Morning, Admin

Company: ABC Enterprises
FY: 2026–27

┌─────────────┬─────────────┬─────────────┬─────────────┐
│ Revenue     │ Receivable  │ Payable     │ Cash/Bank   │
│ ₹12.4 L     │ ₹4.8 L      │ ₹2.1 L      │ ₹7.3 L      │
└─────────────┴─────────────┴─────────────┴─────────────┘

Revenue Trend                    Outstanding Receivables

[Chart]                           [Chart]

Recent Transactions               Tasks / Alerts

[Table]                           [List]
```

Widgets:

- Revenue
- Expenses
- Profit
- Cash
- Bank balance
- Receivables
- Payables
- Sales
- Purchases
- Inventory value
- Low stock
- Overdue invoices
- GST payable
- Recent transactions
- Pending approvals
- Bank reconciliation
- AI insights

Widgets must be configurable.

---

# 16. KPI Cards

Each KPI card:

```text
Label
Primary Value
Comparison
Optional trend
```

Example:

```text
Revenue

₹12,45,800

↑ 12.4% vs last month
```

Avoid unnecessary icons.

---

# 17. Tables

Accounting applications require excellent tables.

Structure:

```text
Header
Filter Row
Data Rows
Totals
Pagination
```

Example:

```text
Invoice No. | Date | Customer | Amount | Status | Actions
-----------------------------------------------------------
INV-00124   | 01/10| ABC Ltd  | ₹50,000| Paid   | ...
INV-00125   | 01/10| XYZ Ltd  | ₹25,000| Due    | ...
```

Rules:

- Numeric columns right aligned.
- Dates consistently formatted.
- Text columns left aligned.
- Status centered or left aligned.
- Amount columns use tabular numerals.
- Avoid excessive vertical borders.
- Use subtle horizontal separators.
- Highlight selected rows.
- Support keyboard navigation.

Density modes:

```text
Compact
Comfortable
Spacious
```

Default:

```text
Comfortable
```

---

# 18. Filters

Filters should appear above tables.

Example:

```text
Date: [01/04/2026 - 30/09/2026]
Customer: [All]
Status: [All]
Amount: [Any]

[Apply] [Reset]
```

Advanced filters can open in a drawer.

---

# 19. Forms

Forms should be clean and compact.

Example:

```text
Customer Name *
[ ABC Enterprises                         ]

GSTIN
[ 27XXXXXXXXXXXXXX                        ]

Phone
[ +91 XXXXX XXXXX                         ]

Credit Limit
[ ₹ 1,00,000                              ]

                    [Cancel] [Save]
```

Input height:

```text
Default: 40px
Compact: 34px
```

States:

```text
Default
Hover
Focus
Filled
Disabled
Read-only
Error
Success
Loading
```

---

# 20. Buttons

## Primary

```text
Background: #2563EB
Text: #FFFFFF
```

Use for:

- Save
- Create
- Submit
- Post
- Approve

## Secondary

```text
Background: #FFFFFF
Border: #CBD5E1
Text: #334155
```

## Destructive

```text
Background: #DC2626
Text: #FFFFFF
```

## Ghost

Transparent background.

Use for secondary actions and cancellation.

Sizes:

```text
Large      44px
Default    40px
Small      34px
Icon       36px
```

---

# 21. Voucher Entry Design

Voucher entry is one of the most important screens.

Design for speed.

```text
┌───────────────────────────────────────────────────────────┐
│ Sales Invoice                              Ctrl+F8        │
├───────────────────────────────────────────────────────────┤
│ Invoice No. [INV-00124]      Date [01/10/2026]           │
│ Party       [ABC Enterprises ▼]                          │
│                                                           │
│ Item       Qty     Rate       Discount       Amount       │
│ --------------------------------------------------------- │
│ Product A  2       5,000      5%             9,500        │
│ Product B  1       2,500      0%             2,500        │
│                                                           │
│                         Subtotal           ₹12,000        │
│                         CGST               ₹1,080         │
│                         SGST               ₹1,080         │
│                         Grand Total        ₹14,160        │
│                                                           │
│ [Save Draft]             [Post Invoice]                  │
└───────────────────────────────────────────────────────────┘
```

Voucher rules:

- Tab through fields logically.
- Enter selects autocomplete.
- F4 opens master selection.
- F2 changes date where appropriate.
- Ctrl+S saves.
- Esc closes dialogs.
- Numeric inputs accept formatted values.
- Totals update immediately.
- Tax calculations must be visually transparent.
- Unsaved changes must be indicated.

---

# 22. Sales and Purchase Screens

Use a common voucher editor architecture.

Sales Invoice sections:

```text
Header
Customer
Invoice Details
Items
Discounts
Taxes
Additional Charges
Payment Terms
Notes
Totals
Actions
```

Purchase Invoice uses the same visual structure.

Clearly distinguish:

```text
Purchase
Purchase Return
Sales
Sales Return
```

Do not redesign each voucher from scratch.

---

# 23. Ledger Screen

```text
ABC Enterprises

Opening Balance                 ₹50,000 Dr

Date       Particulars       Debit       Credit       Balance
-------------------------------------------------------------
01/10      Sales Invoice     50,000                   1,00,000 Dr
03/10      Receipt                       30,000         70,000 Dr

Closing Balance                                        ₹70,000 Dr
```

Use strong visual separation for opening, transactions and closing.

---

# 24. Chart of Accounts

Tree interface:

```text
Assets
 ├─ Current Assets
 │   ├─ Cash
 │   ├─ Bank Accounts
 │   └─ Receivables
 └─ Fixed Assets

Liabilities
 ├─ Payables
 └─ Loans

Income
Expenses
Equity
```

Support:

- Expand/collapse
- Search
- Create
- Edit
- Move
- View ledger
- Context menu

---

# 25. Inventory Design

Navigation:

```text
Stock Dashboard
Stock Items
Stock Groups
Categories
Units
Warehouses
Batches
Serial Numbers
Price Lists
Stock Transfers
Stock Adjustments
Manufacturing
Inventory Reports
```

Inventory dashboard KPIs:

```text
Total Stock Value
Low Stock Items
Out of Stock
Stock In
Stock Out
Inventory Turnover
```

Stock item page:

```text
Product Name
SKU
Barcode
Category
Unit
Tax Rate

Opening Stock
Current Stock
Reserved
Available

Purchase Rate
Selling Rate

Warehouse Distribution

Recent Stock Movements
```

---

# 26. GST Design

Navigation:

```text
GST Dashboard
GST Configuration
Sales GST
Purchase GST
Input Tax Credit
Output Tax
GSTR-1
GSTR-3B
GST Reconciliation
HSN/SAC Summary
Tax Exceptions
```

Dashboard:

```text
Output Tax
Input Tax Credit
Net Tax Liability
Pending Reconciliation
Exceptions
```

Use clear explanatory labels and avoid unexplained abbreviations.

---

# 27. Reports

Reports prioritize readability over decoration.

Example:

```text
Profit & Loss

For the period:
01 Apr 2026 - 30 Sep 2026

Income
  Sales                         ₹25,00,000
  Other Income                    ₹80,000

Expenses
  Purchases                     ₹12,00,000
  Salaries                       ₹4,00,000
  Rent                           ₹1,20,000

Net Profit                       ₹8,60,000
```

Every report should provide:

```text
Date Range
Filter
Columns
Group By
Refresh
Export
Print
Share
Save View
```

Support drill-down:

```text
Profit & Loss
   ↓
Sales
   ↓
Customer
   ↓
Invoice
   ↓
Voucher
```

---

# 28. Banking

Navigation:

```text
Bank Dashboard
Bank Accounts
Transactions
Bank Reconciliation
Deposits
Withdrawals
Transfers
Bank Statements
```

Bank reconciliation can use:

```text
BOOKS                     BANK STATEMENT

01/10 ₹25,000             01/10 ₹25,000 ✓
02/10 ₹12,500             03/10 ₹8,500
04/10 ₹4,500              04/10 ₹4,500 ✓
```

---

# 29. Receivables / Payables

Receivables dashboard:

```text
Total Receivable
Current
Due
Overdue
90+ Days
```

Aging:

```text
0–30
31–60
61–90
90+
```

Use the same design language for payables.

---

# 30. Approval Workflow

Show:

```text
Draft
  ↓
Submitted
  ↓
Under Review
  ↓
Approved
  ↓
Posted
```

Use a horizontal stepper where space permits.

Status badges:

```text
Draft        Gray
Pending      Amber
Approved     Blue
Posted       Green
Paid         Green
Overdue      Red
Cancelled    Gray
Failed       Red
```

---

# 31. Notifications

Notification drawer:

```text
Notifications

Today

GST reconciliation has 12 exceptions
10 min ago

Invoice INV-00124 was approved
1 hour ago

Low stock: Product A
2 hours ago

[Mark all as read]
```

Avoid excessive notification noise.

Toast examples:

```text
Invoice saved successfully.

Invoice could not be saved.
Check the highlighted fields.

This invoice exceeds the customer's credit limit.
```

---

# 32. Modals

Use dialogs only when necessary.

Example:

```text
Delete Ledger?

This action cannot be undone.

[Cancel] [Delete]
```

Require confirmation for:

- Delete
- Cancel posted transaction
- Irreversible actions
- Bulk destructive actions
- Restore backup
- Closing financial year
- Major configuration changes

Do not require confirmation for routine saves.

---

# 33. Empty / Loading / Error States

Good empty state:

```text
No customers yet.

Create your first customer to start recording sales.

[Create Customer]
```

Use skeleton loading for large pages.

Use concise loading messages:

```text
Saving...
Syncing...
Generating report...
```

Error states must explain:

1. What happened
2. Why it may have happened
3. What the user can do

Example:

```text
Unable to load GST data

The tax service did not respond.

[Retry]
```

---

# 34. Authentication and Company Selection

Login:

```text
┌───────────────────────────────────────┐
│            PRODUCT LOGO               │
│                                       │
│        Welcome back                   │
│                                       │
│ Email                                 │
│ [________________________]            │
│ Password                              │
│ [________________________]            │
│                                       │
│ [          Sign In          ]         │
│ Forgot password                       │
└───────────────────────────────────────┘
```

Company selection:

```text
Select Company

ABC Enterprises
Retail • Pune

XYZ Industries
Manufacturing • Mumbai

[Create Company]
```

Financial year:

```text
2026–27
2025–26
2024–25
```

Current year must be clearly marked.

---

# 35. Settings

Organize settings by category:

```text
General
Company
Financial Year
Accounting
Inventory
GST
Tax
Banking
Payroll
Users
Permissions
Notifications
Integrations
Backup
Security
AI
```

Avoid one extremely long settings page.

---

# 36. Users and Permissions

User table:

```text
User
Role
Status
Last Login
Permissions
Actions
```

Permission matrix:

```text
Module          View   Create   Edit   Delete   Approve
Sales            ✓       ✓       ✓       ✕        ✓
Purchase         ✓       ✓       ✓       ✕        ✓
Reports          ✓       ✕       ✕       ✕        ✕
```

Provide:

```text
Select All
Clear All
Reset to Role Defaults
```

---

# 37. Dark Mode

Use a true dark theme.

```text
Background       #0F172A
Surface          #111827
Surface 2        #1E293B
Border           #334155

Text Primary     #F8FAFC
Text Secondary   #CBD5E1
Text Muted       #94A3B8

Primary          #3B82F6
Success          #22C55E
Warning          #F59E0B
Error            #EF4444
```

Support:

```text
Light
Dark
System
```

Do not simply invert light-mode colors.

---

# 38. Accessibility

Target:

```text
WCAG 2.2 AA
```

Requirements:

- Keyboard navigation
- Visible focus state
- Proper labels
- Tooltips for icon-only buttons
- Sufficient contrast
- Do not rely solely on color
- Screen-reader-friendly semantic structure where supported
- Error messages associated with fields

---

# 39. Keyboard-First UX

Global shortcuts:

```text
Ctrl + K       Global Search
Ctrl + S       Save
Ctrl + N       New
Ctrl + P       Print
Ctrl + F       Search
Ctrl + E       Export
Esc            Close
Enter          Confirm / Open
Tab            Next field
Shift + Tab    Previous field
```

The implementation may add accounting-specific shortcuts.

Do not allow shortcut conflicts.

---

# 40. Command Palette

```text
> Create Sales Invoice
> Create Purchase Invoice
> Open Ledger
> Open GST Dashboard
> Search Customer
> Create Stock Item
> Open Bank Reconciliation
> Backup Company
```

Support keyboard navigation and fuzzy search.

---

# 41. Context Menus

Example ledger context menu:

```text
Open
Edit
Create Voucher
View Ledger
View Transactions
Export
Print
Delete
```

Destructive actions should be visually separated.

---

# 42. Icons

Use one consistent library.

Recommended:

```text
Lucide Icons
```

Sizes:

```text
Small       16px
Default     20px
Large       24px
Navigation  20px
Hero        28–32px
```

Do not mix icon styles.

---

# 43. Cards

Use cards for:

- KPIs
- Dashboard widgets
- Summary information
- Grouped settings

Do not put every form inside a card.

Preferred:

```text
Flat page
+ subtle sections
+ cards only where useful
```

---

# 44. Breadcrumbs

Example:

```text
Sales / Invoices / INV-00124
```

Clickable ancestors.

Current page is not clickable.

---

# 45. Date and Currency

Date picker must support:

- Manual typing
- Calendar
- Today
- Yesterday
- Current month
- Current financial year
- Custom range

Default Indian currency formatting:

```text
₹1,25,000.00
```

Support configurable currencies.

Never store formatted currency strings in the database.

Use configurable decimal precision:

```text
Quantity      2.000
Rate          ₹1,250.00
Amount        ₹2,500.00
Percentage    18.00%
```

---

# 46. Invoice Print Design

Invoice:

```text
Company Header
Company Address
GSTIN
Invoice Number
Invoice Date

Customer Details

Items Table

Subtotal
Discount
Tax
Additional Charges

Grand Total

Amount in Words

Bank Details
Terms & Conditions
Authorized Signatory
```

Print preview should provide:

```text
Zoom
Page navigation
Paper size
Margins
Orientation
Printer
PDF export
```

---

# 47. Import / Export

Export:

```text
Export Report

Format:
○ Excel
○ CSV
○ PDF

Columns:
☑ All visible columns
☐ Include hidden columns

[Export]
```

Import wizard:

```text
Step 1: Upload File
Step 2: Map Columns
Step 3: Validate
Step 4: Preview
Step 5: Import
```

Validation errors must be shown before data is committed.

---

# 48. Backup

```text
Backup

Last backup:
01 Oct 2026, 10:42 AM

Automatic Backup:
[ON]

Frequency:
Daily

Location:
D:\Backups

[Backup Now]
[Restore]
```

Restore requires strong confirmation.

---

# 49. Audit Trail

Show unobtrusively:

```text
Last modified by:
Admin

01 Oct 2026, 10:42 AM
```

Audit detail:

```text
Field: Credit Limit
Old: ₹50,000
New: ₹1,00,000
Changed by: Admin
Time: 10:42 AM
```

---

# 50. AI Assistant

AI should be a secondary capability.

Example:

```text
┌────────────────────────────────────┐
│ ✦ AI Assistant                     │
├────────────────────────────────────┤
│ Ask about your business...         │
│                                    │
│ "Why did expenses increase?"       │
│                                    │
│ Suggested questions                │
│ • Show overdue customers           │
│ • Explain this report              │
│ • Find unusual transactions        │
└────────────────────────────────────┘
```

AI must not silently modify financial records.

Any action that changes data requires explicit confirmation.

---

# 51. AI Insights and OCR

Example insight:

```text
AI Insight

Purchases increased by 18.4% this month,
mainly due to raw material purchases.

[View Analysis]
```

Where practical, AI explanations should show the underlying data.

OCR flow:

```text
Drop invoice here

or

[Browse Files]

Supported:
PDF, JPG, PNG
```

Then:

```text
Detected Fields

Vendor       ABC Supplies
Invoice No.  INV-7821
Date         01/10/2026
Total        ₹48,500

[Review & Create Purchase]
```

Never automatically post financial transactions without confirmation.

---

# 52. Micro-interactions

Use subtle animation around:

```text
150–200ms
```

For:

- Dropdown opening
- Sidebar transitions
- Toast appearance
- Modal opening
- Hover states
- Tab switching

Support reduced-motion settings.

---

# 53. Responsive / Desktop Behavior

Primary target:

```text
Desktop / Laptop
```

Minimum:

```text
1280 × 720
```

Recommended:

```text
1366 × 768
1920 × 1080
2560 × 1440
```

Support:

- Maximize
- Restore
- Minimize
- Resizable panels
- Persistent sidebar state
- Resizable table columns
- Persistent column preferences

---

# 54. Split View and Master-Detail

Use split views for:

- Customers
- Vendors
- Stock items
- Ledgers
- Bank accounts
- Users

Example:

```text
┌───────────────────┬────────────────────────────┐
│ Ledger List       │ Ledger Details             │
│                   │                            │
│ ABC               │ ABC Enterprises            │
│ XYZ               │ Transactions               │
│ PQR               │                            │
└───────────────────┴────────────────────────────┘
```

Allow resizing.

---

# 55. Offline / Connection State

Show:

```text
● Connected
● Syncing
● Offline
```

For cloud functionality:

```text
Last synchronized:
10:42 AM
```

---

# 56. Performance UX

The UI must remain responsive with:

```text
10,000+ customers
100,000+ transactions
100,000+ stock records
Large reports
```

Use:

- Pagination
- Virtualized tables
- Lazy loading
- Background processing
- Cached reference data

Do not load entire datasets unnecessarily.

---

# 57. Security UX

Sensitive operations should communicate clearly:

```text
Administrator permission required.

This operation will modify posted accounting data.
```

Use re-authentication for especially sensitive actions if configured.

---

# 58. Localization

Support:

- English
- Indian date formats
- Indian number formatting
- Multiple currencies
- Multiple tax systems
- Future regional languages

Do not hard-code labels into components.

Use translation keys:

```text
sales.invoice.title
sales.invoice.customer
sales.invoice.total
sales.invoice.save
```

---

# 59. Screen Inventory

## Authentication

```text
Login
Forgot Password
Reset Password
2FA
Company Selection
Financial Year Selection
```

## Dashboard

```text
Main Dashboard
Business Overview
Notifications
Tasks
```

## Accounting

```text
Chart of Accounts
Groups
Ledgers
Payment
Receipt
Contra
Journal
Sales
Purchase
Credit Note
Debit Note
```

## Sales

```text
Customers
Quotations
Sales Orders
Delivery Notes
Sales Invoices
Sales Returns
Receivables
```

## Purchases

```text
Suppliers
Purchase Orders
Receipt Notes
Purchase Invoices
Purchase Returns
Payables
```

## Inventory

```text
Stock Items
Stock Groups
Categories
Units
Warehouses
Batches
Serial Numbers
Stock Journal
Stock Transfer
Physical Stock
Manufacturing
```

## Tax

```text
GST Dashboard
GST Configuration
GSTR Reports
GST Reconciliation
TDS
TCS
```

## Banking

```text
Bank Accounts
Bank Transactions
Bank Reconciliation
Deposits
Withdrawals
Transfers
```

## Reports

```text
Balance Sheet
Profit & Loss
Trial Balance
Day Book
Cash Book
Bank Book
Ledger
Outstanding
Stock Summary
Sales Register
Purchase Register
Tax Reports
Management Reports
```

## Management

```text
Payroll
Attendance
Expenses
Fixed Assets
Budgets
Cost Centres
Loans
Recurring Transactions
```

## Administration

```text
Users
Roles
Permissions
Branches
Integrations
Backup
Audit Trail
Settings
```

---

# 60. Dashboard Personalization

Users can:

- Add widgets
- Remove widgets
- Reorder widgets
- Resize widgets
- Save dashboard layouts
- Reset dashboard

Different roles should have different default dashboards.

Role defaults:

### Business Owner

- Revenue
- Profit
- Cash
- Receivables
- Payables
- Business trends

### Accountant

- Vouchers
- Ledgers
- GST
- Reconciliation
- Reports

### Sales User

- Customers
- Quotations
- Orders
- Invoices
- Receivables

### Inventory User

- Stock
- Warehouses
- Transfers
- Low stock
- Purchase

### Administrator

- Users
- Permissions
- Integrations
- Backup
- Audit

---

# 61. PySide6 Architecture

If using PySide6:

```text
ui/
├── theme/
│   ├── colors.py
│   ├── typography.py
│   ├── spacing.py
│   └── stylesheet.py
│
├── components/
│   ├── buttons/
│   ├── inputs/
│   ├── tables/
│   ├── dialogs/
│   ├── navigation/
│   └── feedback/
│
├── layouts/
│   ├── app_shell.py
│   ├── dashboard.py
│   └── split_view.py
│
└── pages/
    ├── sales/
    ├── purchases/
    ├── inventory/
    ├── accounting/
    ├── gst/
    └── reports/
```

Keep business logic outside UI components.

---

# 62. Web Frontend Architecture

If using React:

```text
src/
├── components/
├── layouts/
├── pages/
├── features/
├── hooks/
├── services/
├── stores/
├── theme/
├── utils/
└── types/
```

Use reusable design tokens.

Do not put API logic directly inside visual components.

Recommended:

```text
React
TypeScript
Tailwind CSS or CSS Modules
Lucide Icons
TanStack Table
React Hook Form
Zod
Recharts
```

Backend:

```text
FastAPI
SQLAlchemy
PostgreSQL
Pydantic
```

---

# 63. Design Tokens

Centralize all design values.

Example:

```python
COLORS = {
    "primary": "#2563EB",
    "primary_dark": "#1D4ED8",
    "navy": "#172554",
    "background": "#F8FAFC",
    "surface": "#FFFFFF",
    "text": "#0F172A",
    "text_secondary": "#475569",
    "border": "#E2E8F0",
    "success": "#16A34A",
    "warning": "#D97706",
    "error": "#DC2626",
    "info": "#0284C7",
    "ai": "#7C3AED",
}
```

Do not hard-code colors throughout the application.

---

# 64. Reusable Component Library

Create:

```text
AppShell
Sidebar
TopBar
Breadcrumbs
GlobalSearch
CommandPalette

Button
IconButton
Input
Select
Combobox
DatePicker
Checkbox
Radio
Switch

Table
DataGrid
Pagination
FilterBar

Card
KPI
Badge
Alert
Toast
Tooltip

Modal
Drawer
Dropdown
ContextMenu

Form
FormSection
FormField

VoucherEditor
InvoiceEditor
LedgerViewer
ReportViewer

EmptyState
LoadingState
ErrorState
```

Every reusable component should document:

```text
Purpose
Anatomy
Variants
States
Properties
Keyboard behavior
Accessibility
Examples
Do / Don't
```

---

# 65. Recommended Project Design Structure

```text
design/
├── README.md
├── colors.md
├── typography.md
├── spacing.md
├── components.md
├── navigation.md
├── forms.md
├── tables.md
├── vouchers.md
├── reports.md
├── dashboards.md
├── accessibility.md
├── dark-mode.md
└── design-tokens.json
```

---

# 66. Development Sequence

Build in this order:

```text
Phase 1
Design Tokens
Theme
Typography
Icons
Global Components

Phase 2
Application Shell
Sidebar
Topbar
Navigation
Search
Command Palette

Phase 3
Authentication
Company Selection
Financial Year

Phase 4
Dashboard

Phase 5
Masters
Customers
Suppliers
Ledgers
Stock Items

Phase 6
Voucher Engine UI

Phase 7
Sales / Purchase

Phase 8
Inventory

Phase 9
GST

Phase 10
Banking

Phase 11
Reports

Phase 12
Payroll / Expenses / Assets

Phase 13
AI Features

Phase 14
Accessibility
Performance
Polish
```

Do not implement the entire UI in one giant unstructured component.

---

# 67. UX Quality Checklist

Before declaring a screen complete:

```text
[ ] Visual hierarchy is clear
[ ] Primary action is obvious
[ ] Keyboard navigation works
[ ] All fields have labels
[ ] Validation states exist
[ ] Loading state exists
[ ] Empty state exists
[ ] Error state exists
[ ] Success feedback exists
[ ] Responsive behavior works
[ ] Dark mode works
[ ] Accessibility checked
[ ] Long text handled
[ ] Large data handled
[ ] Financial numbers aligned
[ ] Currency formatting correct
[ ] Destructive actions protected
```

---

# 68. Design Acceptance Criteria

The application is visually complete only when:

1. Every major module follows the same design language.
2. Navigation is consistent.
3. Tables behave consistently.
4. Forms behave consistently.
5. Voucher screens use a common editor architecture.
6. Reports use a common toolbar.
7. Light and dark themes are complete.
8. Keyboard navigation works across primary workflows.
9. All financial totals are visually prominent.
10. Error and validation states are implemented.
11. The UI works at 1280×720 and above.
12. No major screen looks like a generic CRUD page.
13. Components are reusable.
14. Colors are centralized as design tokens.
15. Accessibility is considered from the beginning.

---

# 69. Do / Don't

## Do

- Keep accounting workflows fast.
- Use consistent alignment.
- Use semantic colors.
- Provide keyboard shortcuts.
- Keep important totals visible.
- Support drill-down.
- Show validation errors clearly.
- Make tables highly usable.
- Preserve user context.
- Use realistic accounting data during development.

## Don't

- Copy Tally branding.
- Copy exact proprietary layouts.
- Build everything as cards.
- Use excessive animations.
- Hide important financial information.
- Use color as the only status indicator.
- Create different interaction patterns for similar modules.
- Force users through unnecessary wizards.
- Hard-code financial calculations into presentation components.
- Use placeholder lorem ipsum.

---

# 70. Final Visual Direction

The final visual identity should combine:

```text
Professional Navy
        +
Modern Blue
        +
Clean White Surfaces
        +
Slate Neutral Colors
        +
Semantic Green / Amber / Red
        +
Subtle Purple AI Accent
        +
Compact Accounting Tables
        +
Keyboard-First UX
        +
Strong Financial Hierarchy
```

The product should feel like a modern professional accounting and business-management application with the operational efficiency expected from established accounting software, while maintaining a distinctive and original interface.

---

# 71. Final Claude Development Prompt

Use this document as the visual design authority.

> Build the application as a serious production-grade accounting and ERP product.
>
> Treat this document as the visual design authority.
>
> Do not create generic CRUD screens.
>
> Maintain one consistent design system across the entire application.
>
> Use centralized design tokens for colors, typography, spacing, borders, shadows and component states.
>
> Prioritize accounting workflow speed, keyboard navigation, financial readability, data density and reliability.
>
> Every major interaction must have clear states.
>
> Every financial number must be formatted and aligned correctly.
>
> Never sacrifice usability for visual decoration.
>
> Keep the interface professional, restrained and modern.
>
> Build reusable components before building large pages.
>
> Reuse the same components across Sales, Purchase, Accounting, Inventory, GST, Banking and Reports.
>
> The application should look like software that a real business could use every day.
>
> Implement the UI in modules rather than attempting the entire application in one step.
>
> After completing each module, verify visual consistency, keyboard navigation, validation, loading, empty, error and success states before moving to the next module.

---

# End of Design Specification
