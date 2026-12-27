# Business Expense Tracking

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.

## Proprietary source snapshot

This repository contains proprietary JAVA1KIND™ source code created by Devin B. Royal. Publication of this source does not grant a licence to use, copy, modify, distribute, or create derivative works, except where a separate licence file in this repository expressly grants those rights.

Repository visibility at publication: **public**.

### Included source components

- `.` — source component `portfolio-completion-20261211/MS09-BUSINESS-EXPENSE-TRACKING` (33 files)

Runtime state, credentials, private keys, environment files, dependency directories, databases, logs, backups, and generated build caches were excluded from this snapshot.

---

## Project README

<!-- Copyright © 2026 Devin B. Royal. All Rights Reserved. -->
# Business Expense Tracking Platform
JAVA1KIND™ white-label micro-SaaS. **Product ID:** J1K-MS-BET-009 | **Port:** 5109 | **Version:** 1.0.0

Local-first Flask + SQLite expense tracker. Log expenses with description,
Decimal amount, date, category, project, and a receipt note; dashboard shows
expense count, total spent, this-month total, and recent expenses; export your
expenses to CSV. Categories and projects are shared reference lists; expenses
are scoped to the signed-in user. First run creates the admin account
(password at least 8 characters). CSRF-protected forms; binds 127.0.0.1 by
default (set HOST to widen).

## Run (no Docker required)
```bash
./install.sh   # creates a venv under ~/.java1kind/J1K-MS-BET-009 and installs requirements
./start.sh     # http://127.0.0.1:5109  (PORT / DATA_DIR / BRAND_NAME env overrides)
```
Docker is optional and never required; the plain Python path above is first-class.

## Honest limitations
Receipts are text notes only — no receipt file upload/OCR. No approval
workflow, reimbursement, bank/card feeds, multi-currency, or email reminders.
Single SQLite database; no SSO/MFA. White-label via BRAND_NAME.
<!-- Copyright © 2026 Devin B. Royal. All Rights Reserved. -->

---

Created by Devin B. Royal

Copyright © 2026 Devin B. Royal. All Rights Reserved.
