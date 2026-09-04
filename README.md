# NetAudit

NetAudit is a web-based MikroTik RouterOS configuration audit and risk assessment system for BCA Project III. A user uploads a RouterOS `.rsc` export, the application parses the configuration, runs security and network validation rules, calculates a score, and generates remediation guidance.

## Included features

- User registration, login, logout, and private audit history
- Safe `.rsc` or `.txt` upload with a 2 MB limit
- Custom RouterOS parser for section-based and terse exports
- IP, DHCP, service, firewall, and NAT validation
- Weighted security score and severity classification
- Evidence, explanation, remediation, and suggested RouterOS commands
- PDF and CSV report export
- Re-analysis and audit deletion
- Sample insecure MikroTik configuration
- Unit tests for parser and core validation rules
- SQLite by default, optional PostgreSQL through environment variables

## Quick start on Windows

```powershell
python -m venv .venv
.venv\Scripts\activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

Open `http://127.0.0.1:8000`.

## Quick start on Linux or macOS

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
python manage.py migrate
python manage.py createsuperuser
python manage.py runserver
```

## Test with the included sample

1. Register an account.
2. Open **New Audit**.
3. Upload `samples/unsafe-router.rsc`.
4. Open the generated findings and export the report.

## Export a safe MikroTik test file

In MikroTik RouterOS terminal:

```routeros
/export terse file=netaudit-sample
```

Download `netaudit-sample.rsc` from the RouterOS file list. Do not use `show-sensitive`.

## Run tests

```bash
python manage.py test
```



## Current analysis scope

- `/ip address`
- `/ip pool`
- `/ip dhcp-server`
- `/ip dhcp-server network`
- `/ip service`
- `/ip firewall filter`
- `/ip firewall nat`

The application does not connect to a router and never executes generated commands.




<!-- [rev-8071] Docs updated 04 Sep 2026 -->
