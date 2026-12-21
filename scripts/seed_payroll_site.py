"""Seed the dummy payroll site (payroll.localhost).

    bench --site payroll.localhost execute <this file's run>
       (copy to apps dir or paste; run via:)
    bench --site payroll.localhost execute frappe.utils.bench_helper... 

Simplest: bench --site payroll.localhost console, then exec this file.
Or: cd apps/timepro && ../../env/bin/python -c ... — use:
    bench --site payroll.localhost execute scripts.seed_payroll_site.run
after symlink/copy into a site module path.

Creates: Company, Employees (matched on attendance_device_id to the TimePro
PINs), Payroll Settings based on Attendance, a Basic salary component +
structure + assignments, and an API user with keys (printed — save them as
the export_token on the TimePro side).
"""

import frappe

COMPANY = "Dummy Payroll Co"
PINS = {"42": "Sim One", "7": "Sim Two"}
API_USER = "timepro-export@dummy.local"


def run():
	company = _company()
	_payroll_settings()
	_holiday_setup(company)
	employees = _employees(company)
	structure = _salary_structure(company)
	_assign(structure, employees)
	token = _api_user()
	frappe.db.commit()
	print("\n=== seed done ===")
	print(f"company: {company}")
	print(f"employees: {employees}")
	print(f"structure: {structure}")
	print(f"API token for export_token on TimePro side:\n  {token}")


def _company():
	name = frappe.db.get_value("Company", {"abbr": "DPC"}, "name") or COMPANY
	if frappe.db.exists("Company", name):
		return name
	doc = frappe.get_doc(
			{"doctype": "Company", "company_name": COMPANY, "abbr": "DPC",
			 "default_currency": "INR", "country": "India"}
		)
	doc.insert(ignore_permissions=True)
	return doc.name


def _payroll_settings():
	doc = frappe.get_single("Payroll Settings")
	doc.payroll_based_on = "Attendance"
	doc.consider_marked_attendance_on_holidays = 0
	# days with no Attendance doc at all count as unpaid — this is what
	# actually makes device-driven attendance constrain payroll
	doc.consider_unmarked_attendance_as = "Absent"
	doc.save(ignore_permissions=True)


def _holiday_setup(company):
	"""Salary slips throw without a resolvable holiday list (HRMS v16
	resolves via Holiday List Assignment, not the Employee/Company
	legacy fields alone). One company-level assignment covers everyone."""
	hl = frappe.db.get_value(
		"Holiday List", {"holiday_list_name": "DPC Holidays 2026"}, "name"
	)
	if not hl:
		hl = frappe.get_doc(
			{"doctype": "Holiday List", "holiday_list_name": "DPC Holidays 2026",
			 "from_date": "2026-04-01", "to_date": "2027-03-31",
			 "weekly_off": "Sunday"}
		).insert(ignore_permissions=True).name
	if frappe.db.get_value("DocType", "Holiday List Assignment", "name"):
		if not frappe.db.exists(
			"Holiday List Assignment",
			{"applicable_for": "Company", "assigned_to": company, "docstatus": 1},
		):
			frappe.get_doc(
				{"doctype": "Holiday List Assignment", "holiday_list": hl,
				 "applicable_for": "Company", "assigned_to": company,
				 "from_date": "2026-04-01"}
			).insert(ignore_permissions=True).submit()
	else:
		frappe.db.set_value("Company", company, "default_holiday_list", hl)
	# Payroll Entry validates the payable account type
	payable = f"Payroll Payable - {frappe.db.get_value('Company', company, 'abbr')}"
	if frappe.db.exists("Account", payable):
		frappe.db.set_value("Account", payable, "account_type", "Payable")


def _employees(company):
	out = []
	for pin, name in PINS.items():
		emp = frappe.db.get_value("Employee", {"attendance_device_id": pin}, "name")
		if not emp:
			first, last = name.split(" ", 1)
			emp = frappe.get_doc(
				{
					"doctype": "Employee",
					"first_name": first,
					"last_name": last,
					"gender": "Male",
					"date_of_birth": "1990-01-01",
					"date_of_joining": "2020-01-01",
					"company": company,
					"status": "Active",
					"attendance_device_id": pin,
				}
			).insert(ignore_permissions=True).name
		out.append(emp)
	return out


def _salary_structure(company):
	comp = frappe.db.get_value("Salary Component", {"salary_component": "Basic"}, "name")
	if not comp:
		comp = frappe.get_doc(
			{
				"doctype": "Salary Component",
				"salary_component": "Basic",
				"salary_component_abbr": "BASIC",
				"type": "Earning",
			}
		).insert(ignore_permissions=True).name
	name = "E2E Monthly"
	if frappe.db.exists("Salary Structure", name):
		return name
	doc = frappe.get_doc(
		{
			"doctype": "Salary Structure",
			"name": name,
			"company": company,
			"payroll_frequency": "Monthly",
			"earnings": [{"salary_component": "Basic", "amount": 30000}],
		}
	)
	doc.insert(ignore_permissions=True)
	doc.submit()
	return doc.name


def _assign(structure, employees):
	for emp in employees:
		if frappe.db.exists(
			"Salary Structure Assignment",
			{"employee": emp, "docstatus": 1, "salary_structure": structure},
		):
			continue
		frappe.get_doc(
			{
				"doctype": "Salary Structure Assignment",
				"employee": emp,
				"salary_structure": structure,
				"from_date": "2026-01-01",
				"base": 30000,
				"company": frappe.db.get_value("Employee", emp, "company"),
			}
		).insert(ignore_permissions=True).submit()


def _api_user():
	if not frappe.db.exists("User", API_USER):
		frappe.get_doc(
			{
				"doctype": "User",
				"email": API_USER,
				"first_name": "TimePro Export",
				"send_welcome_email": 0,
				"roles": [{"role": "HR Manager"}],
			}
		).insert(ignore_permissions=True)
	user = frappe.get_doc("User", API_USER)
	user.api_key = user.api_key or frappe.generate_hash(length=15)
	secret = frappe.generate_hash(length=15)
	user.api_secret = secret
	user.save(ignore_permissions=True)
	return f"{user.api_key}:{secret}"
