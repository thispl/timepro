"""Attendance export — pushes finalized Attendance rows to the internal
payroll server using ONLY stock Frappe REST endpoints. No timepro code (or
any custom code) is required on the payroll side:

    GET  /api/resource/Employee            – device PIN -> employee map
    GET  /api/resource/Attendance          – existing-doc check
    POST /api/resource/Attendance          – create draft
    POST /api/method/frappe.client.submit  – submit

Config (Timepro Settings):
    export_url       – payroll base URL, e.g. https://payroll.internal
    export_token     – API token of a payroll-side user ("key:secret")
    export_site_name – target frappe site name if it differs from URL host
    export_enabled   – master switch
    export_last_sync – watermark of the last successful push
"""

import json

import frappe
from frappe.utils import now_datetime, today

ENDPOINT_TIMEOUT = 30
BATCH = 500
READ_ROLES = ("System Manager", "HR Manager", "HR User")


def _settings():
	return frappe.get_cached_doc("Timepro Settings")


def _enabled():
	s = _settings()
	return s.get("export_enabled") and s.get("export_url")


def _request(settings, method, path, **kw):
	import requests

	headers = {"Content-Type": "application/json"}
	token = settings.get_password("export_token", raise_exception=False)
	if token:
		# token stored as "key:secret" (Frappe style) or a raw bearer
		headers["Authorization"] = (
			f"token {token}" if ":" in token else f"Bearer {token}"
		)
	if settings.get("export_site_name"):
		headers["X-Frappe-Site-Name"] = settings.export_site_name

	url = settings.export_url.rstrip("/") + path
	r = requests.request(method, url, headers=headers, timeout=ENDPOINT_TIMEOUT, **kw)
	r.raise_for_status()
	data = r.json()
	return data.get("data", data)


def _employee_map(settings):
	"""Payroll-side {attendance_device_id: employee_name} for mapping our
	device PINs to the payroll server's own employee ids."""
	rows = _request(
		settings, "GET", "/api/resource/Employee",
		params={
			"fields": json.dumps(["name", "attendance_device_id"]),
			"filters": json.dumps([["status", "=", "Active"]]),
			"limit_page_length": 10000,
		},
	)
	return {e["attendance_device_id"]: e["name"] for e in rows if e.get("attendance_device_id")}


def _existing_attendance(settings, employee, date):
	rows = _request(
		settings, "GET", "/api/resource/Attendance",
		params={
			"fields": json.dumps(["name", "status"]),
			"filters": json.dumps(
				[["employee", "=", employee],
				 ["attendance_date", "=", date],
				 ["docstatus", "=", 1]]
			),
			"limit_page_length": 1,
		},
	)
	return rows[0] if rows else None


def _create_attendance(settings, doc):
	"""POST /api/resource creates a draft; submit it right after so payroll
	counts it (submitted docs only)."""
	created = _request(settings, "POST", "/api/resource/Attendance", json=doc)
	_request(
		settings, "POST", "/api/method/frappe.client.submit",
		json={"doc": created},
	)
	return created.get("name")


def _push_row(settings, emp_map, row):
	"""Returns 'created' | 'exists' | 'no_employee'. Raises on HTTP errors."""
	employee = frappe.db.get_value("Employee", row.employee, "attendance_device_id") or ""
	target = emp_map.get(employee)
	if not target:
		return "no_employee"
	if _existing_attendance(settings, target, str(row.attendance_date)):
		return "exists"
	_create_attendance(
		settings,
		{
			"doctype": "Attendance",
			"employee": target,
			"attendance_date": str(row.attendance_date),
			"status": row.status,
			"working_hours": row.working_hours,
			"in_time": str(row.in_time) if row.in_time else None,
			"out_time": str(row.out_time) if row.out_time else None,
			"company": row.company,
		},
	)
	return "created"


def export_attendance(date=None, force=False):
	"""Push submitted Attendance docs for `date` (default: yesterday — the
	day payroll actually needs) to the payroll server. Scheduled daily;
	idempotent (existing payroll-side docs are left untouched)."""
	settings = _settings()
	if not force and not _enabled():
		return {"sent": 0, "reason": "export disabled"}

	date = str(date or frappe.utils.add_days(today(), -1))
	rows = frappe.get_all(
		"Attendance",
		filters={"attendance_date": date, "docstatus": 1},
		fields=["employee", "attendance_date", "status", "working_hours",
			"in_time", "out_time", "company"],
		limit=BATCH,
	)
	if not rows:
		return {"sent": 0, "date": date}

	try:
		emp_map = _employee_map(settings)
	except Exception as e:
		frappe.log_error(f"employee map fetch failed: {e}", "Timepro: attendance export")
		return {"sent": 0, "date": date, "error": f"employee map: {e}"}

	stats = {"date": date, "created": 0, "exists": 0, "no_employee": 0, "errors": []}
	for row in rows:
		try:
			result = _push_row(settings, emp_map, row)
			stats[result] += 1
		except Exception as e:
			stats["errors"].append(f"{row.employee}/{date}: {e}")

	if stats["errors"]:
		frappe.log_error(
			"; ".join(stats["errors"][:20]), "Timepro: attendance export",
		)
	else:
		frappe.db.set_value(
			"Timepro Settings", "Timepro Settings",
			"export_last_sync", now_datetime(), update_modified=False,
		)
		frappe.db.commit()

	stats["sent"] = stats["created"]
	return stats


@frappe.whitelist()
def export_now(date=None):
	"""Manual 'Export now' — same path, any date."""
	frappe.only_for(READ_ROLES[:2])
	return export_attendance(date=date, force=True)
