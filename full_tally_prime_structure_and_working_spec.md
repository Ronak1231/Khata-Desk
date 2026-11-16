# Full TallyPrime-Inspired Accounting ERP Structure & Working Specification

> Original implementation specification for a professional Python accounting ERP. It is inspired by documented accounting-software workflows, not a reproduction of TallyPrime proprietary code, branding, assets, or exact screens.

## 1. Product Operating Model

The application must behave as one connected accounting system, not unrelated CRUD pages.

```text
Company
  -> Financial Year
  -> Configuration
  -> Masters
  -> Transactions / Vouchers
  -> Accounting + Inventory + Tax Posting
  -> Reports
  -> Drill-down
  -> Audit / Compliance
```

Core principle: **Enter data once, derive every relevant view from the posted transaction.**

Example:

```text
Sales Invoice
 -> Customer Ledger
 -> Sales Ledger
 -> Inventory Movement
 -> GST Output
 -> Receivable
 -> Sales Register
 -> P&L
 -> Balance Sheet
```

---

## 2. Startup and Gateway

Startup:

```text
Splash / Loading
 -> Authentication
 -> Company Selection
 -> Financial Year Selection
 -> Gateway / Dashboard
```

Main shell:

```text
+-------------------------------------------------------------------+
| Company | FY | GoTo/Search | Quick Create | Alerts | Help | User |
+--------------------+----------------------------------------------+
| Gateway / Navigation| Breadcrumb / Context                        |
| Dashboard           +----------------------------------------------+
| Accounting           |                                              |
| Sales                |                  Work Area                    |
| Purchase             |                                              |
| Inventory            |                                              |
| Banking              |                                              |
| GST                  |                                              |
| Payroll              |                                              |
| Reports              |                                              |
| Masters              |                                              |
| Utilities            |                                              |
| Administration       |                                              |
+----------------------+----------------------------------------------+
| Status / keyboard shortcut hints                                  |
+-------------------------------------------------------------------+
```

Gateway provides quick access to:

- Accounting vouchers
- Sales and purchase
- Inventory
- Banking
- GST/tax
- Payroll
- Reports
- Masters
- Utilities
- Administration
- Recent activity
- Alerts/tasks

---

## 3. GoTo / Universal Search

Shortcut: `Ctrl + K`

Search across:

- Pages
- Reports
- Ledgers
- Customers
- Suppliers
- Stock items
- Vouchers
- Invoices
- Settings
- Actions
- Help

Example:

```text
> Create Sales Invoice
> ABC Enterprises
> Profit & Loss
> HDFC Bank Ledger
> GST Reconciliation
> Create Customer
> Create Stock Item
```

Result types should be visually identified as:

```text
ACTION | REPORT | MASTER | TRANSACTION | SETTING | HELP
```

---

## 4. Context-Sensitive Action Panel

Every major screen should expose relevant actions without forcing users to hunt through menus.

Ledger actions:

```text
Create Voucher
View Ledger
Alter
Export
Print
Email
Share
Filter
Compare Period
Drill Down
```

Invoice actions:

```text
Save
Save & Print
Print
Export PDF
Email
Share
Duplicate
Cancel
Edit
View Ledger
View Stock
Audit Trail
```

---

## 5. Company Architecture

A company contains:

```text
Company Profile
Financial Years
Configuration
Users / Roles
Branches
Accounting Masters
Inventory Masters
Tax Configuration
Transactions
Reports
Audit History
Attachments
Backups
```

### Company creation

```text
Basic Details
 -> Address / Contact
 -> Financial Year
 -> Books Beginning From
 -> Currency / Decimal Places
 -> Accounting Features
 -> Inventory Features
 -> Tax Features
 -> Security
 -> Create Company
```

Fields:

- Company Name
- Mailing Name
- Address
- Country
- State
- PIN
- Phone
- Email
- Website
- Financial Year Beginning
- Books Beginning From
- Base Currency
- Decimal Places

---

## 6. Financial Year

Every transaction belongs to a financial year.

Example:

```text
FY 2026-27
01-Apr-2026 -> 31-Mar-2027
```

Financial year controls:

- Voucher numbering
- Opening balances
- Reports
- GST periods
- Outstanding
- Profit & Loss
- Balance Sheet
- Inventory reporting

Support multiple financial years per company and easy switching.

---

## 7. Configuration Architecture

```text
Company Settings
├── General
├── Accounting
├── Inventory
├── GST / Tax
├── Banking
├── Payroll
├── Security
├── Voucher Numbering
├── Printing
├── Email
├── Notifications
├── Integrations
├── Backup
└── Advanced
```

Do not scatter configuration randomly across screens.

---

## 8. Masters vs Transactions

### Masters

Long-lived reusable definitions:

```text
Account Groups
Ledgers
Customers
Suppliers
Stock Groups
Stock Categories
Stock Items
Units
Warehouses
Batches
Serial Numbers
Cost Centres
Budgets
Bank Accounts
Employees
Assets
Tax Rates
Currencies
Price Lists
```

### Transactions

Business events:

```text
Payment
Receipt
Contra
Journal
Sales
Purchase
Credit Note
Debit Note
Quotation
Sales Order
Purchase Order
Delivery Note
Receipt Note
Stock Journal
Physical Stock
Manufacturing
Payroll
Expenses
Bank Reconciliation
```

---

## 9. Chart of Accounts

```text
Assets
├── Current Assets
│   ├── Cash
│   ├── Bank Accounts
│   ├── Accounts Receivable
│   └── Inventory
└── Fixed Assets
    ├── Furniture
    ├── Computers
    └── Vehicles

Liabilities
├── Payables
├── GST Payable
└── Loans

Income
├── Sales
└── Other Income

Expenses
├── Purchases
├── Salaries
├── Rent
└── Utilities

Equity
└── Capital
```

### Group fields

- Name
- Parent Group
- Nature
- P&L behavior
- Bill-wise behavior
- Cost-centre behavior
- Tax behavior

### Ledger fields

- Name
- Under Group
- Opening Balance
- Dr/Cr
- Mailing Details
- GSTIN / PAN
- Contact
- Bank Details
- Credit Period
- Credit Limit
- Bill-wise Tracking
- Interest Calculation
- Cost Centre
- Tax Classification

---

## 10. Inline Master Creation

While entering a transaction:

```text
Party: [ABC Enterprises ▼]
```

If the master does not exist:

```text
Create New
```

Open a compact master form without leaving the transaction. On save, return to the transaction with the new master selected.

This pattern must also work for:

- Ledgers
- Customers
- Suppliers
- Stock items
- Units
- Warehouses
- Cost centres

---

## 11. Stock Item Master

Fields:

```text
Name
Alias
SKU
Barcode
Stock Group
Category
Unit
Alternate Unit
Tax Rate
HSN/SAC
Opening Quantity
Opening Rate
Opening Value
Purchase Rate
Sales Rate
Reorder Level
Minimum Level
Maximum Level
Batch Tracking
Serial Tracking
Expiry
Warehouse Rules
```

---

## 12. Units / Warehouses / Batches / Serials

Units:

```text
Nos, Kg, Gram, Litre, Meter, Box, Pack, Dozen, Piece, Set, Custom
```

Compound unit example:

```text
1 Box = 12 Pieces
```

Warehouse hierarchy:

```text
Main Warehouse
├── Rack A
├── Rack B
└── Rack C
```

Batch:

```text
Batch Number
Manufacturing Date
Expiry Date
Quantity
Rate
Warehouse
```

Serial:

```text
Serial Number
Item
Purchase
Sale
Warranty
Current Location
Status
```

---

## 13. Common Voucher Engine

All vouchers should use one common transaction framework.

```text
Voucher Header
 -> Type / Number / Date
 -> Party / Reference / Narration
 -> Ledger Entries
 -> Inventory Entries
 -> Tax Entries
 -> Cost Centre Allocations
 -> Bill Allocations
 -> Attachments
 -> Approval
 -> Audit
```

Lifecycle when required:

```text
Draft -> Saved -> Submitted -> Approved -> Posted
                                      -> Edited / Reversed / Cancelled
```

### Non-negotiable accounting rule

```text
Total Debit = Total Credit
```

Use `Decimal`, never floating point, for money.

---

## 14. Payment Voucher

Purpose: money paid.

Example:

```text
Dr Electricity Expense     ₹5,000
    Cr HDFC Bank           ₹5,000
```

Workflow:

```text
Payment
 -> Cash/Bank
 -> Expense/Payee
 -> Amount
 -> Narration
 -> Bill allocation if needed
 -> Save
 -> Post
```

---

## 15. Receipt Voucher

Example:

```text
Dr HDFC Bank              ₹25,000
    Cr ABC Enterprises    ₹25,000
```

Support:

- Against invoice
- Advance
- On-account
- Bill allocation
- Reference

---

## 16. Contra Voucher

For internal cash/bank movement:

```text
Cash -> Bank
Bank -> Cash
Bank -> Bank
```

Example:

```text
Dr HDFC Bank       ₹50,000
    Cr Cash        ₹50,000
```

---

## 17. Journal Voucher

For non-cash adjustments:

- Depreciation
- Accrual
- Provision
- Correction
- Adjustment
- Transfer

Example:

```text
Dr Depreciation Expense          ₹10,000
    Cr Accumulated Depreciation  ₹10,000
```

---

## 18. Sales Cycle

Full workflow:

```text
Customer
 -> Quotation
 -> Sales Order
 -> Delivery Note
 -> Sales Invoice
 -> Receivable
 -> Receipt
 -> Settled
```

Quotation statuses:

```text
Draft / Sent / Accepted / Rejected / Expired / Converted
```

Sales Order tracks:

```text
Ordered / Delivered / Invoiced / Pending / Cancelled
```

Delivery tracks:

```text
Customer / Warehouse / Items / Quantity / Batch / Serial / Order Reference
```

---

## 19. Sales Invoice

Workflow:

```text
Select Customer
 -> Sales Ledger
 -> Items
 -> Quantity
 -> Rate
 -> Discount
 -> Tax
 -> Additional Charges
 -> Payment Terms
 -> Totals
 -> Save / Post
```

Example for ₹1,00,000 taxable + 18% GST:

```text
Dr Customer Receivable     ₹1,18,000
    Cr Sales               ₹1,00,000
    Cr CGST                   ₹9,000
    Cr SGST                   ₹9,000
```

Inventory quantity must decrease according to configured stock rules.

The invoice must automatically affect:

```text
Customer Ledger
Sales Register
GST Output
Outstanding
Stock
P&L
Balance Sheet
```

---

## 20. Purchase Cycle

```text
Supplier
 -> Purchase Order
 -> Receipt Note
 -> Purchase Invoice
 -> Payable
 -> Payment
 -> Settled
```

Purchase Order tracks ordered/received/billed/pending/cancelled.

Receipt Note records received goods, warehouse, batch and serial information.

Purchase Invoice creates appropriate supplier payable, purchase/inventory and input-tax effects.

---

## 21. Credit / Debit Notes

### Credit Note

Use for:

- Sales return
- Customer credit
- Price adjustment
- Tax adjustment

Support reference to original invoice.

### Debit Note

Use for:

- Purchase return
- Supplier debit
- Price adjustment
- Additional charges

Support reference to original purchase invoice.

---

## 22. Inventory Transactions

Support:

```text
Stock Journal
Physical Stock
Material In
Material Out
Stock Transfer
Manufacturing Journal
Delivery Note
Receipt Note
```

### Stock Journal

Use for transfer, consumption, production, conversion and adjustment.

Example:

```text
Raw Material A       -10
Finished Product      +1
```

### Physical Stock

```text
Warehouse
 -> Item
 -> System Quantity
 -> Physical Quantity
 -> Difference
 -> Adjustment
 -> Approval
 -> Post
```

---

## 23. Manufacturing

Optional advanced module:

```text
Bill of Materials
Raw Materials
WIP
Finished Goods
By-products
Scrap
Production Journal
```

Example:

```text
10 Kg Raw Material
 -> Production
 -> 8 Finished Units
 -> Scrap
```

---

## 24. Inventory Valuation

Design a separate valuation engine supporting configurable methods such as:

- FIFO
- Weighted Average
- Standard Cost
- Actual Cost

Do not implement valuation calculations directly inside UI components.

---

## 25. Bill-Wise Accounting

References:

```text
New Ref
Against Ref
Advance
On Account
```

Example:

```text
Invoice       ₹50,000
Receipt       ₹20,000
Outstanding   ₹30,000
```

Receivables reports:

- Customer-wise
- Bill-wise
- Ageing
- Overdue
- Salesperson-wise
- Branch-wise

Payables use the same architecture for suppliers.

Age buckets:

```text
0–30 / 31–60 / 61–90 / 90+
```

---

## 26. Credit Limit / Interest

Customer configuration:

```text
Credit Limit
Credit Period
Block / Warn / Require Approval
```

When an invoice exceeds the limit, behavior must be configurable.

Optional interest configuration:

```text
Rate
Calculation Basis
From Date
Due Date
Grace Period
Simple / Compound
```

---

## 27. Cost Centres and Budgets

Allow dimensions:

```text
Department
Project
Branch
Sales Team
Cost Centre
```

Example:

```text
Salary Expense
    Project A    ₹40,000
    Project B    ₹30,000
```

Budgets:

```text
Budget
Actual
Variance
Remaining
Utilization
```

---

## 28. GST / Tax Architecture

GST configuration:

- Registration Type
- GSTIN
- State
- Taxability
- HSN/SAC
- Tax Rates
- Place of Supply
- Reverse Charge
- ITC
- Export
- SEZ
- E-commerce

Tax flow:

```text
Taxable Value
 -> Place of Supply
 -> Supply Type
 -> Classification
 -> Rate
 -> CGST / SGST / IGST / Cess
 -> Accounting Entries
 -> GST Reports
```

Reports should include configurable versions of:

```text
GSTR-1
GSTR-3B
Sales GST
Purchase GST
Input Tax Credit
Output Tax
HSN/SAC
Tax Liability
Reconciliation
Exceptions
```

Government integrations must be provider adapters, not embedded throughout the accounting engine.

---

## 29. E-Invoice / E-Way Bill Providers

Interfaces:

```text
EInvoiceProvider
  authenticate()
  generate_irn()
  cancel_irn()
  get_status()

EWayBillProvider
  generate()
  update()
  extend()
  cancel()
  get_status()
```

---

## 30. Banking

Bank module:

```text
Bank Accounts
Statements
Import
Matching
Reconciliation
Payment Instructions
e-Payments
Bank Balances
```

Supported input adapters can include CSV, Excel, PDF or APIs depending on provider capabilities.

---

## 31. Bank Reconciliation

Workflow:

```text
Import Statement
 -> Parse
 -> Normalize
 -> Match Existing Entries
 -> Suggest Matches
 -> User Confirmation
 -> Reconcile
 -> Optional Draft Voucher Creation
```

Never silently post automatically generated accounting entries.

---

## 32. Payroll / Expenses / Fixed Assets

Payroll:

```text
Employees
Departments
Attendance
Pay Heads
Salary Structures
Payroll Runs
Payslips
Loans / Advances
Statutory Deductions
Reports
```

Expenses:

```text
Claim -> Employee -> Category -> Amount -> Receipt -> Approval -> Accounting
```

Fixed assets:

```text
Purchase -> Capitalize -> Depreciate -> Transfer / Dispose
```

---

## 33. Recurring Transactions / Loans

Recurring templates:

- Rent
- Subscription
- Salary
- Loan EMI
- Maintenance
- Insurance

Fields:

```text
Frequency
Start Date
End Date
Ledger
Amount
Tax
Narration
Approval
```

Default generated vouchers should be drafts unless explicit auto-posting is configured.

Loans:

```text
Lender
Principal
Interest Rate
Start Date
Tenure
EMI
Schedule
Principal
Interest
Outstanding
Paid
```

---

## 34. Multi-Branch / Multi-Currency

Branches:

```text
Head Office
Pune Branch
Mumbai Branch
Delhi Branch
```

Reports:

```text
Consolidated
Branch-wise
Inter-branch
```

Multi-currency stores:

```text
Foreign Amount
Exchange Rate
Base Currency Amount
Realized Gain/Loss
Unrealized Gain/Loss
```

Historical rates must remain immutable.

---

## 35. Voucher Numbering

Support:

- Automatic/manual numbering
- Prefix/suffix
- Starting number
- Financial-year series
- Branch series
- Separate voucher series

Example:

```text
SI/26-27/00001
SI/26-27/00002
```

Number generation must be concurrency-safe.

---

## 36. Cancellation / Reversal / Posted Edits

Never simply delete posted financial data.

Cancellation records:

```text
Original Voucher
Cancellation Date
Cancelled By
Reason
Audit Event
Reversal / Exclusion
```

Posted edits can be configured as:

```text
Direct Edit
Edit with Audit
Approval Required
Reverse and Re-enter
```

---

## 37. Day Book

Chronological transaction report:

```text
Date       Voucher       Number       Party          Amount
------------------------------------------------------------
01-Oct     Sales         SI-001       ABC Ltd        ₹50,000
01-Oct     Receipt       RV-001       ABC Ltd        ₹20,000
01-Oct     Payment       PV-001       Supplier       ₹10,000
```

Clicking a row opens the source voucher.

---

## 38. Trial Balance

```text
Ledger                    Debit          Credit
------------------------------------------------
Cash                     50,000
Bank                    2,00,000
Customer               1,50,000
Sales                                   4,00,000
```

Always show totals and verify:

```text
Debit = Credit
```

Every meaningful row should support drill-down.

---

## 39. Profit & Loss

```text
Income
  Sales
  Other Income

Cost of Goods / Purchases

Gross Profit

Operating Expenses
  Salary
  Rent
  Electricity
  Marketing

Net Profit
```

Support:

- Current vs previous period
- Variance
- Percentage change
- Budget vs actual
- Drill-down

---

## 40. Balance Sheet

```text
Liabilities
  Capital
  Loans
  Payables
  Tax Liabilities

Assets
  Fixed Assets
  Inventory
  Receivables
  Cash
  Bank
```

Accounting identity:

```text
Assets = Liabilities + Equity
```

---

## 41. Stock Summary / Sales / Purchase Registers

Stock Summary:

```text
Item | Opening | Inward | Outward | Closing | Rate | Value
```

Sales Register:

```text
Date | Invoice | Customer | Taxable | CGST | SGST | IGST | Total | Status
```

Purchase Register follows the same pattern for suppliers.

---

## 42. Report Engine

All reports should use one report framework:

```text
Report Definition
 -> Filters
 -> Query / Read Model
 -> Grouping
 -> Aggregation
 -> Formatting
 -> Drill-down
 -> Export / Print
```

Every report should support where applicable:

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

Save View stores filters, columns, sorting, grouping and period.

---

## 43. Drill-Down Model

A number must be traceable to its source.

Example:

```text
Profit & Loss
 -> Sales
 -> Sales Ledger
 -> Customer
 -> Invoice
 -> Voucher
 -> Ledger Entries
```

Returning from drill-down should preserve the original report context.

---

## 44. Dashboard / Tiles

Dashboard widgets:

- Revenue
- Expenses
- Profit
- Cash
- Bank
- Receivables
- Payables
- Inventory
- GST
- Overdue invoices
- Pending approvals
- Reconciliation exceptions
- Recent transactions
- AI insights

Users can add, remove, reorder, resize and configure widgets.

Role defaults:

```text
Owner: Revenue / Profit / Cash / Receivables
Accountant: Vouchers / Ledgers / GST / Reports
Sales: Customers / Orders / Invoices / Receivables
Inventory: Stock / Warehouses / Low Stock
Admin: Users / Permissions / Backup / Audit
```

---

## 45. Attachments and Document Flow

Attachments can belong to:

```text
Company
Ledger
Customer
Supplier
Voucher
Invoice
Expense
Employee
Asset
```

Support PDF/JPG/PNG/DOCX/XLSX/CSV as appropriate.

Document chain:

```text
Quotation -> Order -> Delivery -> Invoice -> Receipt
PO -> Receipt Note -> Purchase Invoice -> Payment
```

Users must be able to open the chain from any linked document.

---

## 46. Approval Engine

Generic approval configuration:

```text
Module
Transaction Type
Amount Threshold
User / Role
Approval Levels
Escalation
```

Example:

```text
Purchase > ₹1,00,000
 -> Manager
 -> Finance
 -> Posted
```

---

## 47. Audit / Edit Log

Track:

```text
Create
Edit
Delete
Cancel
Approve
Reject
Post
Unpost
Import
Export
Login
Configuration Change
```

Change record:

```text
Object
Field
Old Value
New Value
User
Timestamp
Reason
```

---

## 48. Search

Global search covers:

```text
Masters
Transactions
Reports
Settings
Documents
```

Search examples:

```text
ABC
INV-00124
₹50000
HDFC
GSTIN
```

Use database indexes and proper query strategies.

---

## 49. Import / Export

Import wizard:

```text
Upload
 -> Detect File
 -> Map Columns
 -> Validate
 -> Preview
 -> Import
 -> Summary
```

Support:

- Customers
- Suppliers
- Ledgers
- Stock Items
- Opening Balances
- Transactions
- Bank Statements

Never partially commit silently.

Export:

```text
Excel
CSV
PDF
JSON/XML where needed
```

Respect active filters and report settings.

---

## 50. Backup / Restore

Backup should include:

```text
Company
Masters
Transactions
Configuration
Attachments
Audit
```

Support:

- Manual backup
- Scheduled backup
- Full backup
- Incremental backup where implemented
- Restore validation

Restore requires explicit confirmation and must not silently overwrite production data.

---

## 51. Accounting Posting Engine

This is the core of the application.

```text
User Saves Voucher
 -> Validate
 -> Resolve Masters
 -> Calculate Tax
 -> Calculate Inventory
 -> Build Accounting Entries
 -> Verify Debit = Credit
 -> Validate Stock
 -> Validate Period
 -> Validate Permissions
 -> Post Transaction
 -> Update Read Models / Cache
 -> Create Audit Event
 -> Notify
```

Critical posting must be atomic:

```text
BEGIN
  save voucher
  save ledger entries
  save stock movements
  save tax entries
  save outstanding allocations
  save audit
COMMIT
```

Any failure:

```text
ROLLBACK
```

---

## 52. Domain Architecture

Use:

```text
UI
 ↓
Application Service
 ↓
Domain Rules
 ↓
Accounting / Inventory / Tax Engine
 ↓
Repository
 ↓
Database
```

The UI must never be the authoritative accounting calculator.

Recommended stack:

```text
Python
FastAPI
SQLAlchemy
PostgreSQL
Pydantic
```

SQLite may be used for development/testing.

---

## 53. Database Entities

Minimum entities:

```text
companies
financial_years
branches
users
roles
permissions
user_roles
account_groups
ledgers
ledger_addresses
ledger_tax_profiles
stock_groups
stock_categories
stock_items
units
warehouses
batches
serial_numbers
voucher_types
voucher_series
vouchers
voucher_entries
voucher_inventory_entries
voucher_tax_entries
sales_orders
purchase_orders
quotations
delivery_notes
receipt_notes
cost_centres
budgets
tax_rates
tax_transactions
gst_returns
gst_reconciliations
bank_accounts
bank_transactions
bank_reconciliations
employees
pay_heads
salary_structures
attendance
payroll_runs
fixed_assets
depreciation_entries
expenses
expense_claims
attachments
audit_logs
notifications
recurring_templates
approval_requests
```

---

## 54. API Architecture

Example:

```text
POST /companies
GET /companies
POST /ledgers
GET /ledgers
POST /vouchers
GET /vouchers/{id}
POST /vouchers/{id}/post
POST /vouchers/{id}/cancel
GET /reports/trial-balance
GET /reports/profit-loss
GET /reports/balance-sheet
GET /reports/day-book
GET /inventory/stock-summary
GET /outstanding/receivables
POST /bank/import
POST /bank/reconcile
POST /gst/reconcile
```

External providers must be adapters:

```text
PaymentGateway
BankProvider
GSTProvider
EInvoiceProvider
EWayBillProvider
EmailProvider
WhatsAppProvider
StorageProvider
OCRProvider
AIProvider
```

---

## 55. Keyboard-First Operation

Global:

```text
Ctrl+K     GoTo/Search
Ctrl+N     New
Ctrl+S     Save
Ctrl+P     Print
Ctrl+F     Search
Esc        Close
Enter      Select/Open
Tab        Next field
Shift+Tab  Previous field
```

Accounting shortcuts can include:

```text
F2 Date
F4 Master selection
F8 Sales
F9 Purchase
```

Shortcuts should be configurable and shown in tooltips/status hints.

A complete invoice should be possible mostly through keyboard navigation.

---

## 56. Autocomplete / More Details

Autocomplete:

```text
Type -> Filter -> Arrow keys -> Enter
```

Provide:

```text
Create New
Alter
View
```

Default voucher fields should remain compact:

```text
Party
Date
Items
Quantity
Rate
Tax
Totals
```

Advanced fields appear through `More Details`:

```text
Shipping
Transport
References
Tax details
Cost centre
Project
Batch
Serial
Notes
Attachments
```

---

## 57. Context Preservation

When drilling from report → transaction and returning:

- Preserve report
- Preserve filters
- Preserve date range
- Preserve grouping
- Preserve scroll position where possible

The user should never lose working context unnecessarily.

---

## 58. Concurrency

If two users edit the same voucher:

```text
User A opens
User B opens
User A saves
User B saves
```

Detect stale data and show:

```text
This voucher was modified by another user.

[Reload]
[Compare Changes]
```

Never silently overwrite another user's changes.

---

## 59. Period Lock

Allow administrators to lock periods.

Example:

```text
April 2026 - Locked
May 2026 - Locked
June 2026 - Open
```

Creating/editing/cancelling transactions in locked periods should require configured permission or be blocked.

---

## 60. Duplicate Detection

For purchases and imported data, compare:

```text
Supplier
Invoice Number
Invoice Date
Amount
GSTIN
```

Show:

```text
A similar purchase invoice already exists.
[Review Existing] [Continue] [Cancel]
```

---

## 61. Data Integrity Rules

1. Accounting engine is the source of truth.
2. Reports derive from posted transactions.
3. Never manually maintain P&L, Balance Sheet, Trial Balance, Stock or Outstanding totals.
4. One transaction may appear in many views without duplicating the source transaction.
5. Debit must equal credit.
6. Money uses Decimal.
7. Critical postings are atomic.
8. Posted transactions require controlled reversal/edit behavior.
9. Historical exchange rates are preserved.
10. Material changes are auditable.
11. Government integrations are provider adapters.
12. UI never owns authoritative accounting calculations.

---

## 62. End-to-End Example: Sales Invoice

Input:

```text
Customer = ABC
Item = Laptop
Qty = 2
Rate = ₹50,000
GST = 18%
```

Calculation:

```text
Taxable = ₹1,00,000
CGST = ₹9,000
SGST = ₹9,000
Total = ₹1,18,000
```

Posting:

```text
Dr ABC Receivable     ₹1,18,000
    Cr Sales          ₹1,00,000
    Cr CGST              ₹9,000
    Cr SGST              ₹9,000
```

Inventory:

```text
Laptop
Opening 20
Sold 2
Closing 18
```

Reports affected:

```text
Customer Ledger
Sales Register
GST Output
Outstanding
Stock Summary
P&L
Balance Sheet
Day Book
Audit Log
```

---

## 63. End-to-End Example: Purchase

Input:

```text
Supplier = XYZ Supplies
Item = Raw Material
Qty = 100
Rate = ₹500
GST = 18%
```

The system must calculate the tax, create supplier payable, update inventory according to configuration, create input-tax effects, and expose the transaction through Purchase Register, Supplier Ledger, Outstanding, GST and Stock reports.

---

## 64. Complete Business Cycles

### Sales

```text
Customer
 -> Quotation
 -> Order
 -> Delivery
 -> Invoice
 -> Receivable
 -> Receipt
```

### Purchase

```text
Supplier
 -> Purchase Order
 -> Receipt
 -> Invoice
 -> Payable
 -> Payment
```

### Accounting

```text
Transaction
 -> Voucher
 -> Ledger Posting
 -> Trial Balance
 -> Adjustments
 -> P&L
 -> Balance Sheet
```

### Inventory

```text
Purchase
 -> Stock In
 -> Warehouse
 -> Sale
 -> Stock Out
 -> Valuation
```

### Tax

```text
Configuration
 -> Transaction
 -> Tax Calculation
 -> Tax Ledger
 -> Register
 -> Reconciliation
 -> Return Preparation
```

### Banking

```text
Bank Transaction
 -> Import / Connection
 -> Matching
 -> Voucher
 -> Reconciliation
 -> Bank Balance
```

---

## 65. Testing Strategy

### Unit tests

- Accounting
- Tax
- Inventory
- Outstanding
- Interest
- Depreciation
- Currency

### Integration tests

```text
Sales -> Ledger
Sales -> Inventory
Sales -> GST
Sales -> Outstanding
Purchase -> Payable
Receipt -> Outstanding
Payment -> Outstanding
Bank -> Reconciliation
```

### End-to-end

```text
Create Company
 -> Create Masters
 -> Create Transaction
 -> Post
 -> Open Reports
 -> Drill Down
 -> Audit
```

### Golden accounting test

```text
Sales ₹100,000 + GST 18%
Receivable = ₹118,000
Total Debit = ₹118,000
Total Credit = ₹118,000
```

---

## 66. Development Phases

### Phase 1 — Foundation

```text
Project
Database
Authentication
Company
Financial Year
Theme
Application Shell
```

### Phase 2 — Accounting Core

```text
Groups
Ledgers
Voucher Engine
Payment
Receipt
Contra
Journal
Trial Balance
Day Book
```

### Phase 3 — Sales / Purchase

```text
Customers
Suppliers
Quotation
Orders
Sales
Purchase
Returns
Outstanding
```

### Phase 4 — Inventory

```text
Items
Units
Warehouses
Batches
Stock Journals
Stock Summary
```

### Phase 5 — GST

```text
Tax Engine
Configuration
Reports
Reconciliation
```

### Phase 6 — Banking

```text
Accounts
Import
Matching
Reconciliation
```

### Phase 7 — Reports

```text
P&L
Balance Sheet
Cash Flow
Registers
Analytics
```

### Phase 8 — Enterprise

```text
Users
Branches
Cost Centres
Budgets
Approvals
Audit
```

### Phase 9 — Management

```text
Payroll
Expenses
Assets
Loans
Recurring
```

### Phase 10 — AI

```text
OCR
Natural Language Reports
Anomaly Detection
Insights
```

---

## 67. Module Completion Checklist

A module is complete only when all applicable items exist:

```text
[ ] Master
[ ] Transaction
[ ] Validation
[ ] Accounting impact
[ ] Inventory impact
[ ] Tax impact
[ ] Outstanding impact
[ ] Audit
[ ] Permissions
[ ] Reports
[ ] Drill-down
[ ] Export
[ ] Print
[ ] Keyboard navigation
[ ] Loading state
[ ] Empty state
[ ] Error state
[ ] Success state
[ ] Automated tests
```

---

## 68. Final Claude Development Instructions

Use this file as the **functional architecture authority** and the separate professional design-system MD as the **visual authority**.

Build module-by-module. Do not implement the entire application as one giant component or one response.

For every module, implement the full chain:

```text
Master
 -> Transaction
 -> Validation
 -> Posting
 -> Accounting / Inventory / Tax Effect
 -> Report
 -> Drill-down
 -> Audit
```

Required acceptance workflow:

```text
Create Customer
 -> Create Item
 -> Create Sales Invoice
 -> Post
 -> Customer Ledger
 -> Sales Register
 -> GST Report
 -> Stock Summary
 -> Outstanding
 -> Profit & Loss
 -> Audit Log
```

If any link is missing, the module is incomplete.

Do not:

- Build generic CRUD screens only.
- Hard-code accounting calculations into UI.
- Duplicate posting logic across voucher types.
- Silently post imported or AI-generated transactions.
- Silently overwrite concurrent changes.
- Delete posted financial transactions without traceable cancellation/reversal.
- Store money as floating point.

The final product should be an original, production-grade accounting and business-management system centered on the operational pattern:

```text
Gateway
 -> GoTo
 -> Masters
 -> Vouchers
 -> Posting Engine
 -> Reports
 -> Drill-down
 -> Audit / Compliance
```

# End of Specification
