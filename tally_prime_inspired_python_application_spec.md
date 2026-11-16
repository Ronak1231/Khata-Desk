# Python Accounting & Business Management Application

## TallyPrime-Inspired Full Product Specification for Claude Code

> **Purpose:** This document is a build specification for creating a
> comprehensive Python accounting, invoicing, inventory, taxation,
> banking, payroll, reporting, and business-management application
> inspired by the functional scope of TallyPrime.
>
> **Important:** This is a functional specification, not a request to
> copy TallyPrime's proprietary source code, branding, artwork, exact
> UI, or copyrighted implementation. Build an original application with
> its own name, visual identity, database schema, and code.

------------------------------------------------------------------------

# 1. Product Vision

Build a professional, desktop-first business management and accounting
application for Indian businesses.

The application should allow a business to:

-   Create and manage companies/books.
-   Maintain a complete double-entry accounting system.
-   Create ledgers, groups, cost centres, budgets, and accounting
    masters.
-   Record sales, purchases, receipts, payments, contra, journal, debit
    notes, credit notes, and other vouchers.
-   Generate professional invoices.
-   Manage customers, suppliers, receivables, payables, credit limits,
    and bill-wise outstanding.
-   Maintain inventory, stock groups, categories, warehouses/godowns,
    batches, serial numbers, units, price lists, stock valuation, and
    stock movements.
-   Manage sales and purchase orders.
-   Manage quotations and order fulfilment.
-   Manage delivery notes, receipts, returns, stock transfers, and
    physical stock.
-   Support GST workflows relevant to Indian businesses.
-   Support TDS/TCS and other configurable statutory deductions.
-   Generate e-invoices and e-way-bill workflows through configurable
    integrations where legally/API supported.
-   Import/export data.
-   Reconcile bank statements.
-   Manage payroll, employees, attendance, salary structures, payslips,
    PF/ESI/TDS calculations where enabled.
-   Produce financial statements and operational reports.
-   Provide dashboards and drill-down reporting.
-   Maintain audit trails/edit logs.
-   Provide role-based permissions.
-   Backup, restore, repair, archive, and migrate company data.
-   Support multi-company and multi-user operation.
-   Provide APIs and integration capabilities.
-   Work reliably offline for core accounting operations.
-   Be extensible without rewriting the core accounting engine.

The core principle is:

**Every transaction should update the appropriate accounting, inventory,
taxation, outstanding, and reporting records automatically and
consistently.**

------------------------------------------------------------------------

# 2. Recommended Technology Architecture

## 2.1 Preferred stack

Use Python as the primary language.

Recommended:

-   Python 3.12+
-   FastAPI for backend APIs
-   SQLAlchemy ORM
-   PostgreSQL for production
-   SQLite for local/single-user mode if desired
-   Pydantic for validation
-   Alembic for database migrations
-   PySide6 for a native desktop application OR React/TypeScript
    frontend with FastAPI backend
-   ReportLab for PDF generation
-   openpyxl/pandas for Excel import/export
-   pandas for data processing
-   Redis optionally for caching/background jobs
-   Celery/RQ/APScheduler optionally for scheduled jobs
-   pytest for automated testing
-   structured JSON logging
-   Docker for deployment
-   JWT/session-based authentication
-   bcrypt/Argon2 password hashing
-   cryptography for sensitive local data encryption

Do not make the accounting engine dependent on the UI.

Architecture:

``` text
UI
 |
 | REST/WebSocket/API
 v
Application Services
 |
 +-- Accounting Engine
 +-- Inventory Engine
 +-- Tax Engine
 +-- Banking Engine
 +-- Payroll Engine
 +-- Reporting Engine
 +-- Notification Engine
 +-- Audit Engine
 +-- Import/Export Engine
 |
 v
Repository/Data Access Layer
 |
 v
PostgreSQL / SQLite
```

------------------------------------------------------------------------

# 3. Design Principles

## 3.1 Double-entry integrity

Every accounting voucher must have balanced debit and credit entries.

Invariant:

``` text
SUM(debits) == SUM(credits)
```

No posted accounting voucher should be allowed to create an unbalanced
journal.

## 3.2 Transaction atomicity

Posting one transaction must update all related modules atomically.

Example:

Sales invoice:

``` text
Invoice
 -> Customer receivable
 -> Sales ledger
 -> Output GST
 -> Inventory reduction
 -> COGS
 -> Bill-wise outstanding
 -> Stock movement
 -> GST reporting
 -> Audit log
```

If any required part fails, the transaction should roll back.

## 3.3 Immutable posted history

Do not physically overwrite posted transactions.

Use:

-   Edit
-   Cancel
-   Reverse
-   Amendment
-   Version history
-   Audit log

depending on the business operation.

## 3.4 Drill-down everywhere

A report should be navigable:

``` text
Dashboard
 -> Profit & Loss
 -> Revenue
 -> Sales Ledger
 -> Customer
 -> Invoice
 -> Voucher
 -> Journal entries
```

## 3.5 Configurable business rules

Tax rates, numbering, invoice formats, financial years, permissions,
approval requirements, etc. should be configurable rather than
hard-coded.

------------------------------------------------------------------------

# 4. Company Management

## 4.1 Create Company

Fields:

-   Company name
-   Mailing name
-   Address
-   Country
-   State
-   PIN code
-   Phone
-   Email
-   Website
-   Financial year beginning
-   Books beginning from
-   Base currency
-   Currency symbol
-   Decimal settings
-   Number format
-   Tax registration details
-   GSTIN
-   PAN
-   TAN
-   CIN where applicable
-   MSME/Udyam details where applicable
-   Logo
-   Digital signature configuration
-   Invoice configuration
-   Default invoice numbering
-   Inventory configuration
-   Accounting configuration
-   Payroll configuration
-   Tax configuration

## 4.2 Company actions

-   Create
-   Open
-   Close
-   Alter
-   Duplicate/template
-   Backup
-   Restore
-   Export
-   Import
-   Archive
-   Delete with confirmation
-   Split financial year
-   Migrate
-   Repair
-   Verify
-   Change company password
-   Company statistics
-   Data health check

## 4.3 Multi-company

Allow:

-   Multiple companies
-   Switch company
-   Open multiple companies
-   Consolidated reporting
-   Inter-company transactions
-   Company-specific configuration

------------------------------------------------------------------------

# 5. Financial Year Management

Support:

-   Financial year start/end
-   Multiple financial years
-   Opening balances
-   Closing balances
-   Year-end closing
-   Carry-forward balances
-   Financial-year locking
-   Backdated transaction restrictions
-   Period locking
-   Audit-period locking

India default should support:

``` text
1 April -> 31 March
```

but this must remain configurable.

------------------------------------------------------------------------

# 6. User Authentication & Security

## 6.1 Users

Create:

-   Admin
-   Accountant
-   Manager
-   Sales user
-   Purchase user
-   Inventory user
-   Payroll user
-   Auditor
-   Read-only user
-   Custom roles

## 6.2 Permissions

Permissions must be configurable per:

-   Module
-   Company
-   Voucher type
-   Ledger
-   Warehouse
-   Report
-   Action

Actions:

-   View
-   Create
-   Edit
-   Delete
-   Cancel
-   Approve
-   Export
-   Print
-   Email
-   Configure
-   Backup
-   Restore
-   Manage users

## 6.3 Security features

-   Password policy
-   Session timeout
-   Failed-login lockout
-   2FA optional
-   Device/session management
-   Login history
-   User activity log
-   Audit trail
-   Encryption for sensitive values
-   Database backup encryption
-   Role-based access control

------------------------------------------------------------------------

# 7. Chart of Accounts

The chart of accounts is the foundation of accounting.

Support:

-   Groups
-   Sub-groups
-   Ledgers
-   Parent-child hierarchy
-   Account nature
-   Opening balance
-   Bill-wise tracking
-   Cost centre applicability
-   Interest calculation
-   Tax applicability
-   Bank configuration
-   Credit limit
-   Credit days

Examples:

``` text
Assets
  Current Assets
    Cash
    Bank
    Debtors
    Inventory

Liabilities
  Current Liabilities
    Creditors
    GST Payable
    TDS Payable

Income
  Sales
  Service Income
  Other Income

Expenses
  Purchases
  Salary
  Rent
  Electricity
  Transport
```

------------------------------------------------------------------------

# 8. Ledger Management

Each ledger should contain:

-   Ledger name
-   Parent group
-   Alias
-   Opening balance
-   Debit/Credit nature
-   Address
-   Contact person
-   Phone
-   Email
-   PAN
-   GSTIN
-   State
-   Country
-   Registration type
-   Credit limit
-   Credit period
-   Bill-wise tracking
-   Cost-centre applicability
-   Tax settings
-   Bank details
-   Notes
-   Active/inactive state

Actions:

-   Create
-   Alter
-   Duplicate
-   Merge
-   Deactivate
-   View ledger
-   View ledger transactions
-   View outstanding
-   View ledger statistics

------------------------------------------------------------------------

# 9. Cost Centres and Cost Categories

Support cost accounting.

Features:

-   Cost categories
-   Cost centres
-   Parent/child cost centres
-   Allocation percentage
-   Allocation amount
-   Cost-centre-wise P&L
-   Department-wise expense analysis
-   Project-wise expense analysis
-   Employee/team cost tracking

Example:

``` text
Cost Category: Departments

  Sales
  Marketing
  HR
  IT
  Operations
```

------------------------------------------------------------------------

# 10. Budgets

Support:

-   Ledger budgets
-   Group budgets
-   Cost-centre budgets
-   Department budgets
-   Sales budgets
-   Purchase budgets
-   Expense budgets
-   Inventory budgets

Reports:

-   Budget vs Actual
-   Variance
-   Variance %
-   Monthly trend
-   Department variance

------------------------------------------------------------------------

# 11. Voucher Engine

Create a generic voucher framework.

Every voucher should have:

``` text
Voucher Header
 - id
 - voucher_number
 - voucher_type
 - date
 - company_id
 - financial_year
 - narration
 - reference
 - status
 - created_by
 - approved_by
 - created_at
 - updated_at

Voucher Lines
 - ledger
 - debit
 - credit
 - quantity
 - rate
 - amount
 - tax
 - cost_center
 - inventory_reference
```

Voucher states:

``` text
Draft
Pending Approval
Approved
Posted
Cancelled
Reversed
Amended
```

------------------------------------------------------------------------

# 12. Core Accounting Vouchers

## 12.1 Payment Voucher

Used for outgoing payments.

Examples:

-   Supplier payment
-   Rent
-   Electricity
-   Salary
-   Expense payment

Fields:

-   Date
-   Voucher number
-   Paid-from ledger
-   Paid-to ledger
-   Amount
-   Mode
-   Reference
-   Instrument details
-   Narration
-   Bill allocation

Accounting:

``` text
Expense/Supplier Dr
    To Cash/Bank
```

## 12.2 Receipt Voucher

Used for money received.

``` text
Cash/Bank Dr
    To Customer/Income
```

Support:

-   Customer receipt
-   Advance receipt
-   Other income
-   Bill settlement
-   Multiple allocations

## 12.3 Contra Voucher

Used for transfers between cash/bank accounts.

Examples:

-   Cash deposited into bank
-   Bank withdrawal
-   Bank-to-bank transfer

## 12.4 Journal Voucher

Generic accounting adjustment.

Examples:

-   Depreciation
-   Accrual
-   Provision
-   Adjustment
-   Reclassification

## 12.5 Sales Voucher

Supports:

-   Cash sales
-   Credit sales
-   Goods
-   Services
-   GST
-   Discount
-   Freight
-   Multiple items
-   Multiple taxes
-   Price levels
-   Batch selection
-   Warehouse selection
-   Bill-wise reference

## 12.6 Purchase Voucher

Supports:

-   Cash purchase
-   Credit purchase
-   Goods
-   Services
-   GST
-   Discount
-   Freight
-   Multiple items
-   Purchase orders
-   Receipt references

## 12.7 Credit Note

Use for:

-   Sales return
-   Discount
-   Price adjustment
-   Tax adjustment

## 12.8 Debit Note

Use for:

-   Purchase return
-   Supplier adjustment
-   Additional purchase charges

------------------------------------------------------------------------

# 13. Additional Voucher Types

Implement framework support for:

-   Quotation
-   Sales Order
-   Purchase Order
-   Delivery Note
-   Receipt Note
-   Rejections In
-   Rejections Out
-   Stock Journal
-   Physical Stock
-   Material In
-   Material Out
-   Job Work In
-   Job Work Out
-   Memorandum voucher
-   Optional voucher
-   Reversing journal
-   Payroll voucher
-   Attendance voucher
-   Tax payment voucher
-   Bank payment voucher

------------------------------------------------------------------------

# 14. Bill-wise Accounting

For customers and suppliers.

Support:

-   New reference
-   Against reference
-   Advance
-   On account
-   Credit days
-   Due date
-   Partial payment
-   Multiple bill settlement
-   FIFO settlement option
-   Manual allocation
-   Overdue classification

Reports:

-   Outstanding receivables
-   Outstanding payables
-   Ageing
-   Due today
-   Due this week
-   Overdue
-   Customer-wise
-   Supplier-wise
-   Bill-wise

------------------------------------------------------------------------

# 15. Interest Calculation

Configurable interest:

-   Simple interest
-   Compound interest
-   Rate %
-   Daily/monthly/yearly
-   Due-date based
-   Credit-period based
-   Grace period
-   Debit/credit applicability

Report:

``` text
Principal
Due date
Days overdue
Interest rate
Interest amount
Total payable
```

------------------------------------------------------------------------

# 16. Inventory Master

## 16.1 Stock Groups

Hierarchical groups:

``` text
Electronics
  Mobile Phones
  Laptops
  Accessories
```

## 16.2 Stock Categories

Alternative classification independent of groups.

## 16.3 Stock Items

Fields:

-   Name
-   SKU
-   Item code
-   Group
-   Category
-   Unit
-   Alternate unit
-   HSN/SAC
-   GST rate
-   Purchase rate
-   Selling rate
-   MRP
-   Minimum stock
-   Maximum stock
-   Reorder level
-   Opening quantity
-   Opening rate
-   Opening value
-   Batch tracking
-   Serial tracking
-   Expiry tracking
-   Barcode
-   Brand
-   Model
-   Dimensions
-   Weight
-   Active/inactive

------------------------------------------------------------------------

# 17. Units of Measurement

Support:

-   Simple units
-   Compound units
-   Alternate units
-   Decimal precision

Examples:

``` text
Nos
Kg
Gram
Litre
Metre
Box
Dozen
Piece
```

Compound:

``` text
1 Box = 12 Pieces
```

------------------------------------------------------------------------

# 18. Godowns / Warehouses

Support:

-   Multiple warehouses
-   Warehouse hierarchy
-   Opening stock
-   Stock transfer
-   Warehouse-wise valuation
-   Warehouse-wise reorder levels
-   Warehouse permissions

Example:

``` text
Main Warehouse
  Pune
    Rack A
    Rack B

Mumbai Warehouse
Delhi Warehouse
```

------------------------------------------------------------------------

# 19. Batch Management

Support:

-   Batch number
-   Manufacturing date
-   Expiry date
-   Quantity
-   Rate
-   Warehouse
-   Supplier
-   Purchase reference

Useful for:

-   Pharmaceuticals
-   Food
-   FMCG
-   Chemicals

Reports:

-   Expiring batches
-   Expired stock
-   Batch-wise stock
-   Batch profitability

------------------------------------------------------------------------

# 20. Serial Number Tracking

Support:

-   Serial number
-   Product
-   Purchase date
-   Customer
-   Sale date
-   Warranty start
-   Warranty end
-   Service history
-   Status

Statuses:

``` text
In Stock
Sold
Returned
Under Repair
Scrapped
```

------------------------------------------------------------------------

# 21. Inventory Transactions

Implement:

### Stock Journal

Used for:

-   Stock transfer
-   Manufacturing
-   Consumption
-   Production
-   Conversion

### Physical Stock

Used for physical stock counting.

System must calculate:

``` text
Book Quantity
Physical Quantity
Difference
Adjustment Value
```

### Delivery Note

Reduces/allocates inventory depending on configuration.

### Receipt Note

Records incoming inventory.

### Stock Transfer

Move inventory:

``` text
Warehouse A -> Warehouse B
```

------------------------------------------------------------------------

# 22. Sales Process

Full lifecycle:

``` text
Quotation
  ↓
Sales Order
  ↓
Delivery Note
  ↓
Sales Invoice
  ↓
Receipt
```

Allow direct invoice without previous documents.

Features:

-   Customer selection
-   Item selection
-   Price list
-   Discount
-   Tax
-   Freight
-   Other charges
-   Shipping address
-   Billing address
-   Delivery location
-   Salesperson
-   Reference order
-   Payment terms
-   Due date
-   E-invoice
-   E-way bill
-   PDF
-   Print
-   Email
-   WhatsApp integration placeholder

------------------------------------------------------------------------

# 23. Purchase Process

Full lifecycle:

``` text
Purchase Requisition
  ↓
Purchase Order
  ↓
Receipt Note
  ↓
Purchase Invoice
  ↓
Supplier Payment
```

Features:

-   Supplier
-   Item
-   Quantity
-   Rate
-   Discount
-   Tax
-   Freight
-   Other charges
-   Expected delivery
-   Warehouse
-   Bill reference
-   Due date
-   Payment terms

------------------------------------------------------------------------

# 24. Price Lists

Support multiple price levels:

``` text
Retail
Wholesale
Distributor
VIP
Online
```

Each item can have:

-   Effective date
-   Rate
-   Discount
-   Minimum quantity
-   Maximum quantity

------------------------------------------------------------------------

# 25. Sales/Purchase Order Management

Orders must have:

-   Order number
-   Date
-   Party
-   Items
-   Quantity
-   Rate
-   Expected delivery
-   Status

Statuses:

``` text
Draft
Open
Partially Fulfilled
Fulfilled
Cancelled
Closed
```

Track:

``` text
Ordered
Delivered
Pending
```

------------------------------------------------------------------------

# 26. Manufacturing / Job Work

Provide an extensible manufacturing engine.

Support:

-   Bill of materials
-   Raw materials
-   Finished goods
-   By-products
-   Scrap
-   Production quantity
-   Consumption
-   Material issue
-   Material receipt
-   Job work
-   Job worker
-   Process stages
-   Production cost

Example:

``` text
10 units Product A
requires:
5 kg Material X
2 kg Material Y
```

------------------------------------------------------------------------

# 27. GST Module --- India

The GST engine must be configurable and updated independently from core
accounting.

Support:

-   GST registration
-   GSTIN
-   State
-   Registration type
-   Regular
-   Composition
-   SEZ
-   Deemed exports where applicable
-   HSN
-   SAC
-   CGST
-   SGST
-   IGST
-   UTGST
-   Cess
-   Reverse charge
-   Input tax credit
-   Taxable value
-   Tax rate
-   Place of supply

Do not hard-code tax law assumptions into random UI components.

Create a central:

``` text
TaxRuleEngine
```

that accepts:

``` text
transaction
party
place_of_supply
supply_type
item/service
tax_configuration
effective_date
```

and returns:

``` text
taxable_value
tax_components
tax_rate
tax_amount
compliance_flags
```

------------------------------------------------------------------------

# 28. GST Reports

Implement architecture for:

-   GSTR-1
-   GSTR-3B
-   GSTR-2A reconciliation
-   GSTR-2B reconciliation
-   HSN/SAC summary
-   Outward supplies
-   Inward supplies
-   Input tax credit
-   Output tax
-   Tax liability
-   GST payment
-   GST ledger
-   Amendments
-   Credit/debit notes
-   Exempt supplies
-   Nil-rated supplies
-   Export supplies
-   Interstate supplies

The application should clearly separate:

``` text
Books data
GST computed data
Portal-imported data
Reconciled data
Filed data
```

------------------------------------------------------------------------

# 29. GST Reconciliation

Allow importing government/portal data in supported formats.

Match using configurable keys:

-   GSTIN
-   Invoice number
-   Invoice date
-   Taxable amount
-   Tax amount
-   Document type

Match states:

``` text
Matched
Potential Match
Mismatch
Missing in Books
Missing on Portal
Rejected
Accepted
Pending
```

Show difference columns.

------------------------------------------------------------------------

# 30. E-Invoice

Create an integration abstraction:

``` text
EInvoiceProvider
```

Features:

-   Generate IRN request
-   Receive IRN
-   QR code data
-   Signed invoice data
-   Cancel IRN
-   Fetch status
-   Error handling
-   Retry
-   API credentials
-   Sandbox/production configuration

Do not place credentials directly in source code.

------------------------------------------------------------------------

# 31. E-Way Bill

Support:

-   Generate
-   Update
-   Cancel
-   Extend validity
-   Transporter ID
-   Vehicle number
-   Transport document
-   Part-B information
-   E-way bill number
-   QR/reference data
-   Status tracking

Create:

``` text
EWayBillProvider
```

interface.

------------------------------------------------------------------------

# 32. TDS

Build a configurable TDS engine.

Support:

-   Nature of payment
-   Section
-   Deductee
-   Threshold
-   Rate
-   Exemption
-   Deduction date
-   Payment date
-   Challan
-   TDS payable
-   TDS returns
-   Certificates

Reports:

-   TDS payable
-   TDS deducted
-   Party-wise TDS
-   Section-wise TDS
-   Challan summary
-   Return data

Tax rules must be versioned by effective date.

------------------------------------------------------------------------

# 33. TCS

Support:

-   TCS nature
-   Applicable rate
-   Threshold
-   Collection
-   Customer
-   Section
-   Tax ledger
-   Reporting

------------------------------------------------------------------------

# 34. Payroll

## Employee master

Fields:

-   Employee ID
-   Name
-   Address
-   Contact
-   Email
-   Department
-   Designation
-   Joining date
-   Leaving date
-   Bank account
-   PAN
-   Aadhaar reference where legally appropriate
-   PF details
-   ESI details
-   Salary structure

## Payroll configuration

Components:

-   Basic
-   HRA
-   Allowances
-   Incentives
-   Bonus
-   Overtime
-   Deductions
-   PF
-   ESI
-   Professional tax
-   Income tax/TDS

------------------------------------------------------------------------

# 35. Attendance

Support:

-   Present
-   Absent
-   Half day
-   Leave
-   Overtime
-   Work from home
-   Holiday
-   Weekly off

Reports:

-   Attendance register
-   Employee attendance
-   Monthly summary
-   Overtime

------------------------------------------------------------------------

# 36. Payroll Processing

Workflow:

``` text
Employee setup
 ↓
Attendance
 ↓
Salary calculation
 ↓
Tax/deduction calculation
 ↓
Payroll approval
 ↓
Payroll posting
 ↓
Payslip
 ↓
Payment
```

Generate:

-   Payslips
-   Salary register
-   Payroll journal
-   Department salary
-   Deduction reports
-   Employee cost reports

------------------------------------------------------------------------

# 37. Banking

Bank master:

-   Bank name
-   Account number
-   IFSC
-   Branch
-   Account type
-   Opening balance
-   Currency

Transactions:

-   Deposit
-   Withdrawal
-   Transfer
-   Cheque
-   NEFT
-   RTGS
-   IMPS
-   UPI
-   Card
-   Other modes

------------------------------------------------------------------------

# 38. Bank Reconciliation

Import:

-   CSV
-   Excel
-   Supported bank formats
-   API integrations where available

Matching:

``` text
Exact match
Suggested match
Manual match
Ignore
```

Match based on:

-   Date
-   Amount
-   Reference
-   Description
-   Cheque number
-   UTR

Reports:

-   Reconciled
-   Unreconciled
-   Bank-only
-   Books-only
-   Ageing

------------------------------------------------------------------------

# 39. Cash Management

Support:

-   Cash book
-   Cash-in-hand
-   Petty cash
-   Cash limits
-   Cash flow
-   Daily cash position

Dashboard:

``` text
Opening Cash
+ Receipts
- Payments
= Closing Cash
```

------------------------------------------------------------------------

# 40. Receivables Management

Dashboard:

-   Total receivables
-   Current
-   Overdue
-   Due today
-   Due this week
-   Customer concentration
-   Ageing

Ageing buckets:

``` text
0-30
31-60
61-90
91-180
180+
```

Features:

-   Reminder generation
-   Customer statement
-   Payment history
-   Credit limit alerts
-   Overdue alerts

------------------------------------------------------------------------

# 41. Payables Management

Same architecture for suppliers.

Show:

-   Total payable
-   Due
-   Overdue
-   Upcoming
-   Supplier ageing
-   Supplier statement
-   Payment history

------------------------------------------------------------------------

# 42. Credit Management

Customer-level:

-   Credit limit
-   Credit days
-   Current outstanding
-   Available credit
-   Overdue amount
-   Order hold

Configurable behavior:

``` text
Allow
Warn
Block
```

------------------------------------------------------------------------

# 43. Financial Reports

Core reports:

-   Balance Sheet
-   Profit & Loss
-   Trial Balance
-   Cash Flow
-   Fund Flow
-   Day Book
-   Ledger
-   Group Summary
-   Cash Book
-   Bank Book
-   Receivables
-   Payables
-   Outstanding
-   Ageing
-   Ratio Analysis

------------------------------------------------------------------------

# 44. Trial Balance

Columns:

``` text
Account
Opening Debit
Opening Credit
Current Debit
Current Credit
Closing Debit
Closing Credit
```

Rules:

``` text
Total debit == Total credit
```

Provide drill-down.

------------------------------------------------------------------------

# 45. Profit & Loss

Show:

-   Revenue
-   Cost of goods sold
-   Gross profit
-   Operating expenses
-   Other income
-   Other expenses
-   Profit before tax
-   Tax
-   Net profit

Support:

-   Monthly
-   Quarterly
-   Yearly
-   Comparison period
-   Cost centre
-   Branch
-   Department

------------------------------------------------------------------------

# 46. Balance Sheet

Assets:

-   Fixed assets
-   Current assets
-   Cash
-   Bank
-   Inventory
-   Receivables

Liabilities:

-   Capital
-   Reserves
-   Loans
-   Payables
-   Taxes
-   Other liabilities

------------------------------------------------------------------------

# 47. Cash Flow

Support:

-   Operating activities
-   Investing activities
-   Financing activities

Show:

``` text
Opening cash
Net cash from operations
Net cash from investing
Net cash from financing
Closing cash
```

------------------------------------------------------------------------

# 48. Inventory Reports

Implement:

-   Stock Summary
-   Stock Group Summary
-   Stock Category Summary
-   Stock Item Ledger
-   Stock Movement
-   Stock Ageing
-   Godown Summary
-   Batch Summary
-   Expiry Report
-   Reorder Report
-   Negative Stock Report
-   Slow-moving Stock
-   Fast-moving Stock
-   Stock Valuation
-   Physical Stock Variance
-   Inventory Profitability

------------------------------------------------------------------------

# 49. Inventory Valuation

Support configurable methods:

-   FIFO
-   Weighted Average
-   Standard Cost
-   Moving Average

Do not mix valuation logic with UI.

Create:

``` text
InventoryValuationEngine
```

------------------------------------------------------------------------

# 50. Sales Reports

-   Sales Register
-   Sales by customer
-   Sales by item
-   Sales by salesperson
-   Sales by state
-   Sales by GST rate
-   Sales by warehouse
-   Sales by category
-   Sales order status
-   Sales return
-   Gross margin
-   Invoice profitability

------------------------------------------------------------------------

# 51. Purchase Reports

-   Purchase Register
-   Purchase by supplier
-   Purchase by item
-   Purchase by category
-   Purchase order status
-   Purchase returns
-   Purchase price analysis
-   Supplier performance

------------------------------------------------------------------------

# 52. Business Dashboard

Dashboard cards:

-   Revenue
-   Expenses
-   Net Profit
-   Receivables
-   Payables
-   Cash
-   Bank
-   Inventory value
-   Sales today
-   Purchases today
-   Overdue invoices
-   GST payable
-   Outstanding orders

Charts:

-   Revenue trend
-   Profit trend
-   Sales trend
-   Expense trend
-   Receivables ageing
-   Payables ageing
-   Top customers
-   Top products
-   Stock movement

Allow date filters.

------------------------------------------------------------------------

# 53. Report Engine

Build a reusable report framework.

Every report should support:

-   Date range
-   Company
-   Ledger
-   Group
-   Item
-   Customer
-   Supplier
-   Warehouse
-   Cost centre
-   Voucher type
-   Status
-   Tax type

Features:

-   Search
-   Sort
-   Filter
-   Group
-   Expand/collapse
-   Drill-down
-   Save view
-   Export
-   Print
-   PDF
-   Excel
-   CSV

------------------------------------------------------------------------

# 54. Invoice System

Invoice template builder should support:

-   Company logo
-   Company details
-   Customer details
-   Billing address
-   Shipping address
-   Invoice number
-   Date
-   Due date
-   PO reference
-   Item table
-   HSN/SAC
-   Quantity
-   Rate
-   Discount
-   Tax
-   Subtotal
-   Round-off
-   Total
-   Amount in words
-   Bank details
-   Payment QR
-   Terms
-   Signature
-   Digital signature placeholder
-   E-invoice QR/IRN fields

Templates:

-   Standard
-   Retail
-   Service
-   GST tax invoice
-   Export
-   Custom

------------------------------------------------------------------------

# 55. Document Numbering

Configurable per voucher type:

``` text
INV-2026-00001
INV-2026-00002
```

Support:

-   Prefix
-   Suffix
-   Starting number
-   Financial-year reset
-   Automatic numbering
-   Manual numbering
-   Separate series
-   Branch-wise series

Prevent duplicate numbers where configured.

------------------------------------------------------------------------

# 56. Printing

Support:

-   A4
-   A5
-   Thermal
-   Custom paper sizes
-   Print preview
-   Multiple copies
-   Printer selection
-   PDF output

------------------------------------------------------------------------

# 57. Digital Sharing

Support:

-   PDF
-   Excel
-   CSV
-   Email
-   WhatsApp integration abstraction
-   Shareable report links if cloud mode exists

------------------------------------------------------------------------

# 58. Import / Export

Import:

-   Excel
-   CSV
-   JSON
-   XML
-   Backup files

Export:

-   Excel
-   CSV
-   JSON
-   XML
-   PDF

Provide field mapping:

``` text
External Column -> Internal Field
```

Import process:

``` text
Upload
 ↓
Detect columns
 ↓
Map fields
 ↓
Validate
 ↓
Preview
 ↓
Import
 ↓
Error report
```

Never partially import silently.

------------------------------------------------------------------------

# 59. Data Validation

Validation examples:

-   Duplicate invoice number
-   Invalid GSTIN format
-   Invalid date
-   Negative quantity
-   Invalid ledger
-   Missing tax information
-   Unbalanced voucher
-   Invalid warehouse
-   Invalid unit
-   Credit limit exceeded
-   Closed financial period
-   Missing mandatory fields

Show user-friendly errors.

------------------------------------------------------------------------

# 60. Audit Trail / Edit Log

Track:

-   User
-   Timestamp
-   Action
-   Entity
-   Record ID
-   Previous value
-   New value
-   IP/device where applicable
-   Reason for change
-   Approval

Actions:

``` text
Created
Modified
Deleted
Cancelled
Approved
Posted
Reversed
Imported
Exported
```

Provide:

-   Audit summary
-   User-wise changes
-   Date-wise changes
-   Voucher-wise history
-   Master-wise history
-   Version comparison

------------------------------------------------------------------------

# 61. Backup & Restore

Backup:

-   Manual
-   Scheduled
-   Full
-   Incremental if architecture supports it

Backup contents:

-   Database
-   Company configuration
-   Attachments
-   Templates
-   Tax configuration
-   User configuration

Restore workflow:

``` text
Select backup
 ↓
Validate backup
 ↓
Preview metadata
 ↓
Confirm
 ↓
Restore
 ↓
Verify
```

Never overwrite current production data without explicit confirmation.

------------------------------------------------------------------------

# 62. Attachments / Documents

Allow attaching files to:

-   Customers
-   Suppliers
-   Invoices
-   Purchase bills
-   Payments
-   Employees
-   Ledgers
-   Products

Types:

-   PDF
-   JPG
-   PNG
-   DOCX
-   XLSX

Add:

-   Upload
-   Preview
-   Download
-   Delete according to permission
-   Version

------------------------------------------------------------------------

# 63. Notifications

Notification engine:

-   Invoice overdue
-   Payment due
-   Credit limit exceeded
-   Stock below reorder
-   Expiring batch
-   GST filing deadline
-   Bank reconciliation pending
-   Approval pending
-   Failed integration
-   Backup failure

Channels:

-   In-app
-   Email
-   Optional SMS/WhatsApp provider

------------------------------------------------------------------------

# 64. Approval Workflow

Configurable approval levels.

Example:

``` text
Sales Invoice
 < ₹10,000 -> Auto approve
 ₹10,000-₹1,00,000 -> Manager
 > ₹1,00,000 -> Admin
```

Support:

-   Conditions
-   Approval levels
-   Delegation
-   Rejection
-   Comments
-   Re-submit
-   Approval history

------------------------------------------------------------------------

# 65. Multi-Branch / Cost Centre Architecture

Support:

-   Branches
-   Locations
-   Warehouses
-   Departments
-   Branch-specific users
-   Branch-specific numbering
-   Branch-specific reports
-   Consolidated reports

------------------------------------------------------------------------

# 66. Multi-Currency

Support:

-   Currency master
-   Exchange rates
-   Foreign currency ledgers
-   Foreign invoices
-   Realised gain/loss
-   Unrealised gain/loss
-   Rate history
-   Currency-wise reports

------------------------------------------------------------------------

# 67. Fixed Assets

Asset master:

-   Asset name
-   Category
-   Purchase date
-   Purchase value
-   Location
-   Useful life
-   Depreciation method
-   Residual value
-   Current value
-   Disposal date

Support:

-   Purchase
-   Capitalisation
-   Depreciation
-   Transfer
-   Sale
-   Disposal

Reports:

-   Asset register
-   Depreciation
-   Asset movement
-   Net book value

------------------------------------------------------------------------

# 68. Expense Management

Allow recording:

-   Expense claim
-   Employee expense
-   Vendor expense
-   Recurring expense
-   Reimbursement

Categories:

-   Travel
-   Food
-   Rent
-   Utilities
-   Software
-   Marketing
-   Professional fees

------------------------------------------------------------------------

# 69. Recurring Transactions

Create recurring templates for:

-   Rent
-   Subscription
-   Salary
-   Loan EMI
-   Maintenance
-   Insurance
-   Monthly service invoices

Fields:

-   Frequency
-   Start date
-   End date
-   Next run
-   Auto-post/approval
-   Amount
-   Ledger
-   Tax

------------------------------------------------------------------------

# 70. Loan Management

Support:

-   Loan master
-   Principal
-   Interest rate
-   Tenure
-   EMI
-   Start date
-   Bank/lender
-   Repayment
-   Interest
-   Outstanding principal

Reports:

-   EMI schedule
-   Principal outstanding
-   Interest paid
-   Future obligations

------------------------------------------------------------------------

# 71. GST/Tax Payment Reconciliation

Support:

-   Tax liability
-   Tax paid
-   Challan reference
-   Payment date
-   Bank
-   Difference
-   Outstanding liability

------------------------------------------------------------------------

# 72. Search

Global search must find:

-   Customers
-   Suppliers
-   Ledgers
-   Items
-   Invoices
-   Vouchers
-   Reports
-   Orders
-   Employees

Search by:

-   Name
-   Code
-   Number
-   GSTIN
-   Phone
-   Email
-   Amount
-   Date
-   Reference

Use indexed search for performance.

------------------------------------------------------------------------

# 73. Keyboard-First UX

The application should be usable with keyboard shortcuts.

Examples:

``` text
Ctrl/Cmd + S -> Save
Esc -> Close/Back
Ctrl/Cmd + F -> Search
Ctrl/Cmd + P -> Print
Ctrl/Cmd + E -> Export
Ctrl/Cmd + N -> New
```

Create a configurable shortcut manager.

------------------------------------------------------------------------

# 74. UI Navigation

Recommended main navigation:

``` text
Dashboard

Company
  Company Info
  Company Settings
  Financial Year

Masters
  Ledgers
  Groups
  Customers
  Suppliers
  Items
  Stock Groups
  Warehouses
  Units
  Employees
  Cost Centres
  Tax Masters

Transactions
  Sales
  Purchase
  Receipt
  Payment
  Contra
  Journal
  Debit Note
  Credit Note
  Orders
  Delivery
  Receipt Note
  Stock Journal
  Physical Stock
  Payroll

Inventory
  Stock Summary
  Stock Movement
  Batches
  Serial Numbers
  Warehouses
  Reorder

Banking
  Bank Accounts
  Reconciliation
  Payments
  Statements

Taxation
  GST
  TDS
  TCS
  E-Invoice
  E-Way Bill

Payroll
  Employees
  Attendance
  Salary
  Payslips

Reports
  Financial
  Accounting
  Sales
  Purchase
  Inventory
  Tax
  Banking
  Payroll
  Audit

Administration
  Users
  Roles
  Permissions
  Audit Log
  Backup
  Restore
  Integrations
  Settings
```

------------------------------------------------------------------------

# 75. Core Database Entities

At minimum design tables/entities for:

``` text
companies
financial_years
users
roles
permissions
user_roles

account_groups
ledgers
cost_categories
cost_centres
budgets

voucher_types
vouchers
voucher_lines
bill_allocations

customers
suppliers
addresses
contacts

items
item_groups
item_categories
units
warehouses
warehouse_locations
batches
serial_numbers
stock_transactions
stock_opening_balances
stock_valuations

sales_orders
sales_order_lines
purchase_orders
purchase_order_lines
quotations
quotation_lines
delivery_notes
receipt_notes

tax_rates
tax_rules
gst_registrations
gst_transactions
gst_reconciliations
einvoices
eway_bills
tds_transactions
tcs_transactions

bank_accounts
bank_transactions
bank_imports
bank_reconciliations

employees
employee_groups
salary_structures
salary_components
attendance
payroll_runs
payslips

fixed_assets
depreciation_entries

attachments
notifications
approval_workflows
approval_requests

audit_logs
edit_versions

backup_records
integration_configs
api_credentials

invoice_templates
document_numbering
settings
```

------------------------------------------------------------------------

# 76. Accounting Data Model

Do not calculate financial reports by storing arbitrary totals in many
tables.

Use a reliable accounting ledger/journal model.

Recommended:

``` text
Journal
  Journal Entry
    Account
    Debit
    Credit
```

Example:

Sales of ₹10,000 + ₹1,800 GST:

``` text
Customer        Dr 11,800
    Sales           Cr 10,000
    Output CGST     Cr 900
    Output SGST     Cr 900
```

Inventory impact should be separately represented through inventory
transactions and COGS accounting rules.

------------------------------------------------------------------------

# 77. Transaction Posting Engine

Implement:

``` python
class TransactionPostingService:
    def validate(self, transaction):
        ...

    def calculate(self, transaction):
        ...

    def post(self, transaction):
        ...

    def reverse(self, transaction):
        ...

    def amend(self, transaction):
        ...
```

Posting pipeline:

``` text
Input
 ↓
Validate
 ↓
Calculate taxes
 ↓
Calculate inventory
 ↓
Generate accounting entries
 ↓
Generate outstanding entries
 ↓
Generate compliance records
 ↓
Persist atomically
 ↓
Audit
 ↓
Recalculate/report cache if necessary
```

------------------------------------------------------------------------

# 78. Accounting Engine Interfaces

Create services:

``` python
AccountingService
LedgerService
VoucherService
JournalService
OutstandingService
CostCentreService
BudgetService
InterestService
```

Do not allow UI code to directly manipulate accounting balances.

------------------------------------------------------------------------

# 79. Inventory Engine Interfaces

Create:

``` python
InventoryService
StockMovementService
StockValuationService
BatchService
SerialNumberService
WarehouseService
ReorderService
```

Every stock movement should have:

``` text
item
warehouse
quantity
rate
value
batch
serial
movement_type
reference_document
timestamp
```

------------------------------------------------------------------------

# 80. Tax Engine Interfaces

Create:

``` python
TaxEngine
GSTService
TDSService
TCSService
EInvoiceService
EWayBillService
TaxReconciliationService
```

Tax rules must be versioned.

Example:

``` text
TaxRule
effective_from
effective_to
jurisdiction
transaction_type
rate
conditions
```

------------------------------------------------------------------------

# 81. Reporting Architecture

Reports should query a common service layer.

Example:

``` python
ReportService.get_trial_balance(...)
ReportService.get_profit_loss(...)
ReportService.get_balance_sheet(...)
ReportService.get_stock_summary(...)
ReportService.get_outstanding(...)
```

Do not implement report calculations separately in every UI screen.

------------------------------------------------------------------------

# 82. API Architecture

REST endpoints:

``` text
/api/auth
/api/companies
/api/users
/api/ledgers
/api/groups
/api/items
/api/warehouses
/api/vouchers
/api/sales
/api/purchases
/api/orders
/api/inventory
/api/gst
/api/tds
/api/tcs
/api/banking
/api/payroll
/api/reports
/api/audit
/api/backups
/api/integrations
```

Use:

-   OpenAPI documentation
-   Authentication
-   Authorization
-   Pagination
-   Filtering
-   Sorting
-   Validation
-   Rate limiting
-   Error standardisation

------------------------------------------------------------------------

# 83. Error Handling

Every API error should have:

``` json
{
  "success": false,
  "error_code": "INVALID_GSTIN",
  "message": "GSTIN format is invalid.",
  "details": {},
  "request_id": "..."
}
```

Never expose stack traces to normal users.

Log full technical details securely.

------------------------------------------------------------------------

# 84. Performance Requirements

Target:

-   Normal screens \< 2 seconds
-   Common reports \< 3 seconds for ordinary datasets
-   Search results \< 500 ms where indexed
-   Pagination for large datasets
-   Background processing for:
    -   Large imports
    -   Large exports
    -   GST reconciliation
    -   PDF batch generation
    -   Backups
    -   Scheduled transactions

Do not load millions of rows into memory for one report.

------------------------------------------------------------------------

# 85. Concurrency

For multi-user mode:

-   Database transactions
-   Row-level locking where required
-   Optimistic locking for editable records
-   Voucher-number concurrency control
-   Prevent duplicate posting
-   Idempotency keys for API transactions

Example:

``` text
Two users attempt invoice INV-1024
 -> database lock
 -> first receives INV-1024
 -> second receives INV-1025
```

------------------------------------------------------------------------

# 86. Audit and Compliance Design

For sensitive operations:

``` text
Who?
What?
When?
Before?
After?
Why?
```

Never permanently delete audit records through ordinary user UI.

Administrative purge should require elevated permissions and be
separately logged.

------------------------------------------------------------------------

# 87. Testing Requirements

Create tests for every major accounting scenario.

## Accounting

-   Balanced voucher
-   Unbalanced voucher rejected
-   Payment
-   Receipt
-   Contra
-   Journal
-   Sales
-   Purchase
-   Credit note
-   Debit note

## Inventory

-   Stock receipt
-   Stock issue
-   Transfer
-   Negative stock
-   Batch
-   Expiry
-   Serial number
-   Valuation

## Tax

-   CGST/SGST
-   IGST
-   Tax-inclusive price
-   Tax-exclusive price
-   Reverse charge
-   Credit note tax
-   Debit note tax
-   GST reconciliation

## Banking

-   Import
-   Matching
-   Partial matching
-   Unmatched transactions

## Payroll

-   Salary calculation
-   Attendance
-   Deduction
-   Payslip

------------------------------------------------------------------------

# 88. Demo Dataset

Provide seed data for a fictional company.

Example:

``` text
Company:
ABC Trading Pvt Ltd

Customers:
Retail Customer
XYZ Enterprises
Pune Traders

Suppliers:
ABC Electronics Supplier
Maharashtra Distributors

Products:
Laptop
Monitor
Keyboard
Mouse
Printer

Warehouses:
Main Warehouse
Pune Warehouse

Ledgers:
Sales
Purchase
Cash
HDFC Bank
ICICI Bank
GST Output
GST Input
Rent
Salary
Electricity
```

Create demo transactions so every report has meaningful data.

------------------------------------------------------------------------

# 89. Application Setup Wizard

First launch:

``` text
Welcome
 ↓
Create/Open Company
 ↓
Company details
 ↓
Financial year
 ↓
Accounting settings
 ↓
Inventory settings
 ↓
GST settings
 ↓
Invoice settings
 ↓
Admin account
 ↓
Backup settings
 ↓
Finish
```

------------------------------------------------------------------------

# 90. Settings Architecture

Separate:

``` text
Company Settings
Accounting Settings
Inventory Settings
Tax Settings
GST Settings
Payroll Settings
Banking Settings
Invoice Settings
Printing Settings
Email Settings
Security Settings
Backup Settings
Integration Settings
```

Use feature flags/configuration.

------------------------------------------------------------------------

# 91. Offline-First Requirement

Core functions should work without internet:

-   Company management
-   Ledger creation
-   Accounting vouchers
-   Sales
-   Purchase
-   Inventory
-   Reports
-   Payroll
-   Local printing
-   Local backup

Internet should only be required for services such as:

-   GST portal integration
-   E-invoice
-   E-way bill
-   Bank APIs
-   Email
-   Cloud backup
-   Online license
-   External integrations

If internet fails, queue eligible integration operations for retry.

------------------------------------------------------------------------

# 92. Integration Framework

Create generic connectors:

``` python
BaseIntegration
    authenticate()
    validate()
    send()
    fetch()
    cancel()
    retry()
```

Implement provider adapters independently.

Examples:

``` text
GSTProvider
EInvoiceProvider
EWayBillProvider
BankProvider
EmailProvider
WhatsAppProvider
PaymentProvider
CloudStorageProvider
```

Never hard-code one provider into core accounting logic.

------------------------------------------------------------------------

# 93. Logging

Use structured logs:

``` json
{
  "timestamp": "...",
  "level": "INFO",
  "service": "accounting",
  "user_id": "...",
  "company_id": "...",
  "action": "voucher_posted",
  "voucher_id": "...",
  "request_id": "..."
}
```

Sensitive values must never be logged.

------------------------------------------------------------------------

# 94. Backup Strategy

Recommended:

``` text
Daily automatic backup
Weekly full backup
Monthly archive
```

Allow user-configurable schedules.

Backup verification should validate:

-   File integrity
-   Database integrity
-   Schema version
-   Company metadata

------------------------------------------------------------------------

# 95. Security Requirements

Must implement:

-   Password hashing
-   Secure sessions
-   RBAC
-   CSRF protection where applicable
-   SQL injection protection through ORM/parameterized queries
-   XSS protection
-   File-upload validation
-   File size limits
-   MIME validation
-   Encryption for secrets
-   Secure API credentials
-   No secrets in Git
-   Environment variables
-   Database least privilege
-   Audit logs
-   Backup encryption
-   Rate limiting
-   Secure headers

------------------------------------------------------------------------

# 96. UI Quality Requirements

The application should look like professional commercial accounting
software, not a student CRUD application.

Avoid:

-   Excessive cards
-   Random gradients
-   Huge icons
-   Inconsistent spacing
-   Browser-default tables
-   Excessive popups

Use:

-   Dense but readable business tables
-   Keyboard navigation
-   Searchable dropdowns
-   Inline creation of masters
-   Clear totals
-   Sticky headers
-   Status badges
-   Contextual actions
-   Breadcrumbs
-   Drill-down
-   Responsive layouts
-   Print-friendly screens

------------------------------------------------------------------------

# 97. Master Creation While Transacting

A user should be able to create missing masters without leaving the
transaction.

Example:

While creating a sales invoice:

``` text
Customer dropdown
 -> + Create Customer
 -> modal
 -> save
 -> customer automatically selected
```

Same for:

-   Ledger
-   Item
-   Warehouse
-   Unit
-   Tax configuration

------------------------------------------------------------------------

# 98. Draft and Autosave

Long forms should support:

-   Draft
-   Autosave
-   Resume later
-   Discard
-   Validation before posting

Do not post automatically unless configured.

------------------------------------------------------------------------

# 99. Attachments in Transactions

Invoice:

``` text
Invoice
 + PDF
 + Purchase order
 + Delivery document
 + Supporting documents
```

Store metadata separately from physical files.

------------------------------------------------------------------------

# 100. Report Export

Every important report should have:

``` text
View
Print
PDF
Excel
CSV
JSON
```

Export should preserve filters.

Example:

``` text
Report:
Sales Register

Date:
01-04-2026 to 30-09-2026

Customer:
All

Export:
Excel
```

------------------------------------------------------------------------

# 101. Data Migration

Provide migration framework:

``` text
Legacy Data
 ↓
Import Adapter
 ↓
Validation
 ↓
Mapping
 ↓
Preview
 ↓
Import
 ↓
Reconciliation
```

Do not directly insert unvalidated legacy data into accounting tables.

------------------------------------------------------------------------

# 102. Data Integrity Rules

Examples:

1.  Debit and credit must balance.
2.  Posted voucher cannot be silently deleted.
3.  Stock cannot become negative if negative stock is disabled.
4.  Invoice numbers cannot duplicate within the configured series.
5.  Financial periods can be locked.
6.  Tax transactions must retain their source voucher.
7.  Inventory movements must reference a source transaction.
8.  Bill allocations cannot exceed outstanding balance unless
    advance/adjustment is explicitly allowed.
9.  Bank reconciliation cannot change original book transactions.
10. Audit logs must identify user and timestamp.

------------------------------------------------------------------------

# 103. End-to-End Example: Sales Invoice

User selects:

``` text
Customer: XYZ Enterprises
Item: Laptop
Quantity: 2
Rate: ₹50,000
GST: 18%
```

System calculates:

``` text
Taxable = ₹100,000
CGST = ₹9,000
SGST = ₹9,000
Invoice Total = ₹118,000
```

System creates:

``` text
Receivable Dr ₹118,000
    Sales Cr ₹100,000
    Output CGST Cr ₹9,000
    Output SGST Cr ₹9,000
```

Inventory:

``` text
Laptop
Warehouse: Main
Quantity: -2
```

Outstanding:

``` text
XYZ Enterprises
Outstanding: ₹118,000
Due Date: configured based on credit terms
```

Reports update:

-   Sales
-   GST
-   Receivables
-   Stock
-   P&L
-   Trial Balance

------------------------------------------------------------------------

# 104. End-to-End Example: Purchase

Supplier invoice:

``` text
Purchase ₹50,000
GST 18%
```

System creates:

``` text
Purchase Dr ₹50,000
Input CGST Dr ₹4,500
Input SGST Dr ₹4,500
    Supplier Cr ₹59,000
```

Inventory increases according to the inventory configuration.

Supplier outstanding becomes ₹59,000.

GST input credit becomes available subject to configured rules and
reconciliation.

------------------------------------------------------------------------

# 105. End-to-End Example: Payment

Customer pays ₹50,000:

``` text
Bank Dr ₹50,000
    Customer Cr ₹50,000
```

Bill-wise outstanding reduces.

Bank book updates.

Receivable ageing updates.

------------------------------------------------------------------------

# 106. End-to-End Example: Purchase Order

``` text
Supplier
Product
Quantity
Rate
Expected date
```

Order remains open.

On receipt:

``` text
Ordered: 100
Received: 60
Pending: 40
```

After full receipt:

``` text
Order status = Fulfilled
```

------------------------------------------------------------------------

# 107. End-to-End Example: Bank Reconciliation

Book:

``` text
01 Oct
₹25,000
UTR ABC123
```

Bank statement:

``` text
01 Oct
₹25,000
ABC123
```

System suggests exact match.

User accepts.

Status:

``` text
Reconciled
```

------------------------------------------------------------------------

# 108. End-to-End Example: GST Reconciliation

Books:

``` text
Supplier GSTIN: XXXXXXXXXXXXXXX
Invoice: INV-1001
Taxable: ₹10,000
GST: ₹1,800
```

Portal:

``` text
Supplier GSTIN: XXXXXXXXXXXXXXX
Invoice: INV-1001
Taxable: ₹10,000
GST: ₹1,800
```

Status:

``` text
Matched
```

If GST differs:

``` text
Mismatch
Difference:
Taxable ₹500
GST ₹90
```

------------------------------------------------------------------------

# 109. Recommended Development Phases

Do NOT attempt every module simultaneously.

## Phase 1 --- Foundation

Build:

-   Project structure
-   Database
-   Authentication
-   Company
-   Financial year
-   Users
-   Roles
-   Settings
-   Audit infrastructure

## Phase 2 --- Accounting Core

Build:

-   Chart of accounts
-   Ledgers
-   Groups
-   Vouchers
-   Journal engine
-   Payment
-   Receipt
-   Contra
-   Journal
-   Day book
-   Ledger
-   Trial balance

## Phase 3 --- Sales/Purchase

Build:

-   Customers
-   Suppliers
-   Sales
-   Purchase
-   Credit note
-   Debit note
-   Bill-wise outstanding
-   Invoice PDF
-   Sales/purchase reports

## Phase 4 --- Inventory

Build:

-   Items
-   Units
-   Groups
-   Categories
-   Warehouses
-   Stock movement
-   Stock valuation
-   Orders
-   Delivery/receipt
-   Batch
-   Serial numbers

## Phase 5 --- Financial Reports

Build:

-   P&L
-   Balance sheet
-   Cash flow
-   Outstanding
-   Ageing
-   Stock reports
-   Business dashboard

## Phase 6 --- GST

Build:

-   GST configuration
-   Tax engine
-   GST calculations
-   GST reports
-   Reconciliation
-   E-invoice adapter
-   E-way bill adapter

## Phase 7 --- Banking

Build:

-   Bank accounts
-   Statement import
-   Reconciliation
-   Payment tracking
-   Cash flow

## Phase 8 --- Payroll

Build:

-   Employee
-   Salary structure
-   Attendance
-   Payroll
-   Payslip
-   Statutory deductions

## Phase 9 --- Advanced

Build:

-   Manufacturing
-   Job work
-   Fixed assets
-   Budgets
-   Cost centres
-   Multi-currency
-   Approvals
-   Recurring transactions
-   Loan management

## Phase 10 --- Enterprise

Build:

-   Multi-user concurrency
-   Branches
-   Cloud deployment
-   API integrations
-   Advanced audit
-   Scheduled backup
-   Remote reports
-   Monitoring
-   Security hardening

------------------------------------------------------------------------

# 110. Claude Development Instructions

Claude should behave as a senior software architect and full-stack
Python engineer.

## Mandatory behavior

1.  Do not create a superficial demo.
2.  Do not use fake calculations for accounting.
3.  Do not hard-code report totals.
4.  Do not duplicate business logic across screens.
5.  Keep accounting logic in services.
6.  Keep tax logic in the tax engine.
7.  Keep inventory logic in the inventory engine.
8.  Use database transactions for posting.
9.  Write tests before/alongside complex accounting functionality.
10. Use migrations.
11. Keep secrets outside source code.
12. Document every major module.
13. Keep APIs versioned.
14. Use reusable components.
15. Do not delete posted financial transactions directly.
16. Maintain audit history.
17. Validate all imports.
18. Use decimal arithmetic for money.
19. Never use Python float for financial calculations.
20. Use `Decimal` or database NUMERIC/DECIMAL.

------------------------------------------------------------------------

# 111. Financial Precision

Never calculate monetary values using binary floating-point.

Use:

``` python
from decimal import Decimal
```

Database:

``` text
NUMERIC(18, 2)
```

Tax calculations should use explicit rounding rules.

Quantity precision should be configurable separately.

------------------------------------------------------------------------

# 112. Accounting Engine Rules

The engine must support:

``` python
post_voucher()
reverse_voucher()
amend_voucher()
allocate_bill()
calculate_tax()
calculate_stock()
calculate_cogs()
update_outstanding()
create_audit_entry()
```

These should be services, not UI functions.

------------------------------------------------------------------------

# 113. Recommended Repository Structure

``` text
app/
├── api/
│   ├── routes/
│   └── dependencies/
├── core/
│   ├── config.py
│   ├── security.py
│   └── database.py
├── models/
├── schemas/
├── repositories/
├── services/
│   ├── accounting/
│   ├── inventory/
│   ├── taxation/
│   ├── banking/
│   ├── payroll/
│   ├── reporting/
│   ├── audit/
│   └── integrations/
├── reports/
├── templates/
├── workers/
├── migrations/
├── tests/
└── main.py
```

------------------------------------------------------------------------

# 114. API Naming

Use consistent REST conventions.

Example:

``` text
GET    /api/v1/ledgers
POST   /api/v1/ledgers
GET    /api/v1/ledgers/{id}
PUT    /api/v1/ledgers/{id}
DELETE /api/v1/ledgers/{id}
```

Transactions:

``` text
POST /api/v1/vouchers
POST /api/v1/vouchers/{id}/post
POST /api/v1/vouchers/{id}/cancel
POST /api/v1/vouchers/{id}/reverse
```

Reports:

``` text
GET /api/v1/reports/trial-balance
GET /api/v1/reports/profit-loss
GET /api/v1/reports/balance-sheet
GET /api/v1/reports/stock-summary
GET /api/v1/reports/outstanding
```

------------------------------------------------------------------------

# 115. Database Rules

Use:

-   Foreign keys
-   Unique constraints
-   Check constraints
-   Indexes
-   Composite indexes
-   Soft-delete where appropriate
-   Created/updated timestamps
-   Created_by/updated_by
-   Company ID isolation
-   Financial-year references

Every company-specific record should be scoped correctly to its company.

------------------------------------------------------------------------

# 116. Multi-Tenant Safety

If cloud/multi-company architecture is used:

Every query must respect:

``` text
tenant_id/company_id
```

Never allow one company's data to leak into another.

Implement repository-level tenant filtering rather than trusting UI
filters.

------------------------------------------------------------------------

# 117. Report Drill-Down Contract

Each report row should be able to identify its source.

Example:

``` text
P&L
 -> Sales
 -> Ledger
 -> Invoice
 -> Voucher
```

Use IDs rather than trying to reconstruct the source from display text.

------------------------------------------------------------------------

# 118. UI Screens Required

At minimum:

### Authentication

-   Login
-   Forgot password
-   Change password
-   2FA

### Company

-   Company list
-   Create company
-   Company settings
-   Financial year

### Dashboard

-   Main dashboard

### Masters

-   Ledger list
-   Ledger form
-   Group list
-   Customer list
-   Supplier list
-   Item list
-   Item form
-   Warehouse
-   Unit
-   Tax master
-   Cost centre
-   Employee

### Transactions

-   Voucher list
-   Sales invoice
-   Purchase invoice
-   Receipt
-   Payment
-   Contra
-   Journal
-   Debit note
-   Credit note
-   Sales order
-   Purchase order
-   Delivery note
-   Receipt note
-   Stock journal
-   Physical stock

### Reports

-   Day book
-   Ledger
-   Trial balance
-   P&L
-   Balance sheet
-   Cash flow
-   Outstanding
-   Stock summary
-   Sales register
-   Purchase register
-   GST
-   Bank reconciliation
-   Payroll

### Administration

-   Users
-   Roles
-   Permissions
-   Audit log
-   Backup
-   Restore
-   Integrations
-   Settings

------------------------------------------------------------------------

# 119. UX Rules for Forms

Every financial form should have:

``` text
Header
Party
Date
Reference
Line items
Tax
Totals
Narration
Attachments
Approval
Save Draft
Post
Cancel
Print
```

Keyboard navigation should be predictable.

------------------------------------------------------------------------

# 120. UX Rules for Tables

Every business table should support:

-   Column resize
-   Column visibility
-   Sorting
-   Filtering
-   Search
-   Pagination
-   Export
-   Saved views
-   Row drill-down

------------------------------------------------------------------------

# 121. Accessibility

Support:

-   Keyboard-only navigation
-   Clear focus state
-   Adequate contrast
-   Screen-reader labels
-   Resizable text
-   Error messages adjacent to fields
-   No information conveyed only by color

------------------------------------------------------------------------

# 122. Localization

Design for:

-   English
-   Indian number formats
-   Indian currency
-   Date formats
-   Multiple currencies
-   Future regional language support

Example:

``` text
₹1,00,000.00
```

------------------------------------------------------------------------

# 123. Notifications and Confirmations

Financial operations require clear confirmation.

Example:

``` text
Are you sure you want to cancel Invoice INV-1024?

This will:
- Cancel the invoice
- Reverse accounting entries
- Reverse applicable inventory impact
- Update outstanding
- Record an audit entry
```

Do not use generic "Are you sure?" dialogs for important financial
actions.

------------------------------------------------------------------------

# 124. Reversal Rules

When reversing a posted voucher:

Original:

``` text
Sales Dr/Cr
```

Create a corresponding reversal transaction.

Never simply overwrite the original journal.

------------------------------------------------------------------------

# 125. Cancellation Rules

Cancellation should:

-   Mark source transaction cancelled
-   Generate reversal where required
-   Update outstanding
-   Update inventory
-   Update tax/compliance status
-   Preserve original document
-   Record audit entry

External compliance documents may have separate cancellation rules.

------------------------------------------------------------------------

# 126. Business Intelligence

Add optional analytics:

-   Revenue growth
-   Gross margin
-   Net margin
-   Customer concentration
-   Supplier concentration
-   Average invoice value
-   DSO
-   DPO
-   Inventory turnover
-   Stock ageing
-   Sales growth
-   Expense growth
-   Cash conversion indicators

These should be calculated from the underlying accounting data.

------------------------------------------------------------------------

# 127. AI Features --- Optional Future Module

Keep AI separate from the accounting core.

Potential features:

-   Natural-language report queries
-   Invoice OCR
-   Expense categorisation
-   Bank transaction categorisation
-   Duplicate invoice detection
-   Anomaly detection
-   Cash-flow forecasting
-   Payment-risk alerts
-   Inventory demand forecasting
-   Smart reconciliation suggestions
-   Financial summary assistant

AI must never silently post financial transactions.

Recommended workflow:

``` text
AI suggestion
 ↓
User review
 ↓
Validation
 ↓
User approval
 ↓
Accounting engine
```

------------------------------------------------------------------------

# 128. OCR Invoice Processing

Future module:

``` text
Upload invoice
 ↓
OCR
 ↓
Extract:
 supplier
 invoice number
 date
 items
 quantity
 rate
 tax
 total
 ↓
Validate
 ↓
Match supplier/item
 ↓
User review
 ↓
Create draft purchase voucher
```

Never automatically post OCR results without validation unless
explicitly configured.

------------------------------------------------------------------------

# 129. Fraud / Anomaly Detection

Optional analytics:

Detect:

-   Duplicate invoice numbers
-   Duplicate amounts
-   Unusual discounts
-   Unusual journal entries
-   Backdated transactions
-   Repeated cancellations
-   Unusual user behavior
-   Large manual adjustments
-   Negative stock
-   Unexpected tax rates

Output should be a review alert, not an automatic accusation.

------------------------------------------------------------------------

# 130. Final Acceptance Criteria

The application is not considered complete merely because screens exist.

It must demonstrate:

### Accounting

-   Create company
-   Create ledger
-   Record vouchers
-   Generate journal entries
-   Trial balance balances
-   P&L works
-   Balance sheet works

### Sales

-   Create customer
-   Create item
-   Create invoice
-   Calculate tax
-   Update stock
-   Update receivable
-   Generate PDF

### Purchase

-   Create supplier
-   Record purchase
-   Update stock
-   Update payable
-   Record input tax

### Inventory

-   Receive stock
-   Sell stock
-   Transfer stock
-   View stock summary
-   Calculate valuation

### Banking

-   Import statement
-   Match transactions
-   Reconcile

### Tax

-   Calculate configured GST
-   Produce GST reports
-   Reconcile imported data
-   Keep compliance records

### Payroll

-   Employee
-   Attendance
-   Salary
-   Payslip

### Security

-   Login
-   Roles
-   Permissions
-   Audit logs

### Data

-   Backup
-   Restore
-   Import
-   Export

### Reporting

-   Drill-down
-   Filters
-   Export
-   Print
-   PDF

------------------------------------------------------------------------

# 131. Development Rule for Claude

Build the application incrementally.

For each phase:

1.  Explain architecture.
2.  Create database models.
3.  Create migration.
4.  Create Pydantic schemas.
5.  Create repositories.
6.  Create business services.
7.  Create API routes.
8.  Create UI.
9.  Add validation.
10. Add tests.
11. Add seed/demo data.
12. Run tests.
13. Fix errors.
14. Document the module.
15. Only then move to the next phase.

Do not generate thousands of unrelated files in one response.

Each completed phase must remain runnable.

------------------------------------------------------------------------

# 132. Claude's Definition of Done

For every module:

``` text
[ ] Database model
[ ] Migration
[ ] Validation
[ ] Service layer
[ ] API
[ ] UI
[ ] Permissions
[ ] Audit logging
[ ] Error handling
[ ] Tests
[ ] Seed data
[ ] Reports
[ ] Documentation
```

For financial modules additionally:

``` text
[ ] Double-entry validation
[ ] Decimal calculations
[ ] Transaction atomicity
[ ] Reversal
[ ] Cancellation
[ ] Drill-down
[ ] Audit history
```

------------------------------------------------------------------------

# 133. Critical Accounting Safety Rule

The application must never silently produce financially incorrect
results.

When a transaction cannot be calculated confidently:

``` text
STOP POSTING
SHOW VALIDATION ERROR
PRESERVE DRAFT
EXPLAIN THE PROBLEM
```

Never invent:

-   Tax rates
-   GST rules
-   Accounting entries
-   Exchange rates
-   Payroll rates
-   Statutory thresholds
-   Compliance requirements

These must come from configurable/versioned rules or validated external
sources.

------------------------------------------------------------------------

# 134. Reference Feature Scope

The official TallyPrime documentation describes the product as covering
accounting, inventory, payroll, sales/purchase processes, banking,
taxation/compliance, reporting, security, data management, and connected
services. The current official documentation also describes features
including bill-wise accounting, cost centres, godowns/batches, price
lists, payroll, GST, TDS/TCS, e-invoicing/e-way bills, bank
reconciliation, import/export, backup/restore, user permissions,
audit/edit logs, and report drill-down. The exact availability of
features can vary by TallyPrime release, edition, country,
configuration, and connected service.

Use this document as a **functional scope for an original Python
application**, not as a claim that every implementation detail is
identical to TallyPrime.

------------------------------------------------------------------------

# 135. Official Reference Sources

Use official Tally documentation for validation of TallyPrime feature
scope and current release-specific behavior:

-   TallyPrime Help: https://help.tallysolutions.com/tally-prime/
-   TallyPrime Features & Capabilities:
    https://help.tallysolutions.com/tallyprime-get-started/
-   TallyPrime Feature History:
    https://help.tallysolutions.com/tallyprime-features-release-wise/
-   Accounting in TallyPrime:
    https://help.tallysolutions.com/tally-prime/accounting/accounting-in-tally-prime/
-   Getting Started:
    https://help.tallysolutions.com/getting-started-with-tallyprime/
-   Company Features:
    https://help.tallysolutions.com/set-up-company-features/
-   TallyPrime product overview:
    https://tallysolutions.com/features/other-features/

------------------------------------------------------------------------

# 136. Final Instruction to Claude

**Build this as a real accounting/business-management product, not a
collection of CRUD pages.**

The accounting engine is the source of truth.

The UI is a client of the business services.

The reporting system reads from the accounting/inventory/tax engines.

Every financial transaction must be traceable.

Every important calculation must be testable.

Every modification to posted financial data must be auditable.

Every module must have clear boundaries.

The system must be capable of growing from a single-company local Python
application into a secure multi-user business application.

Start with Phase 1 and Phase 2 only. After those are fully tested and
runnable, continue to the next phase. Do not skip the accounting
foundation to build attractive dashboards first.
