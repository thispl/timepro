"""Scheduled jobs: convert ADMS Punch Log rows into HRMS Employee Checkins."""

import frappe
from frappe.utils import add_to_date, get_datetime, now_datetime

# ZK/eSSL ATTLOG status conventions (varies by firmware; only 0/1 are trusted)
STATUS_TO_LOG_TYPE = {0: "IN", 1: "OUT"}


def process_punch_logs():
	"""Hourly (hook): map unprocessed punch logs to Employee Checkin."""
	settings = frappe.get_cached_doc("Timepro Settings")
	if not settings.get("create_employee_checkins", 1):
		return

	logs = frappe.get_all(
		"ADMS Punch Log",
		filters={"processing_status": ["in", ["Pending", "Unmapped"]]},
		fields=["name", "device", "pin", "punch_time", "punch_status"],
		order_by="punch_time",
		limit=2000,
	)
	for log in logs:
		try:
			_make_checkin(log)
		except Exception:
			frappe.log_error(frappe.get_traceback(), "Timepro: punch log processing")
			frappe.db.set_value(
				"ADMS Punch Log", log.name,
				{"processing_status": "Failed",
				 "error_message": frappe.get_traceback()[-500:]},
				update_modified=False,
			)
	if logs:
		frappe.db.commit()


def _make_checkin(log):
	employee = frappe.db.get_value(
		"Employee", {"biometric_pin": log.pin, "status": "Active"}, "name"
	) or frappe.db.get_value(
		"Employee", {"attendance_device_id": log.pin, "status": "Active"}, "name"
	)
	if not employee:
		frappe.db.set_value(
			"ADMS Punch Log", log.name,
			{"processing_status": "Unmapped",
			 "error_message": f"No active Employee with attendance_device_id={log.pin}"},
			update_modified=False,
		)
		return

	device = frappe.db.get_value(
		"Biometric Device", log.device, ["serial_number", "device_name"], as_dict=True
	)
	punch_dt = get_datetime(log.punch_time)
	log_type = STATUS_TO_LOG_TYPE.get(log.punch_status)
	if not log_type:
		# Unknown/other code — alternate relative to the employee's last checkin
		prev = frappe.db.get_value(
			"Employee Checkin",
			{"employee": employee, "time": ["<", punch_dt]},
			"log_type",
			order_by="time desc",
		)
		log_type = "OUT" if prev == "IN" else "IN"

	checkin = frappe.get_doc(
		{
			"doctype": "Employee Checkin",
			"employee": employee,
			"time": punch_dt,
			"log_type": log_type,
			"device_id": device.serial_number if device else None,
		}
	).insert(ignore_permissions=True)
	frappe.db.set_value(
		"ADMS Punch Log", log.name,
		{"processing_status": "Processed",
		 "employee": employee,
		 "employee_checkin": checkin.name,
		 "error_message": None},
		update_modified=False,
	)


def purge_old_logs():
	"""Daily (hook): drop processed/failed raw logs past the retention window."""
	settings = frappe.get_cached_doc("Timepro Settings")
	days = int(settings.get("log_retention_days") or 90)
	cutoff = add_to_date(now_datetime(), days=-days)
	frappe.db.delete(
		"ADMS Punch Log",
		{"modified": ["<", cutoff], "processing_status": ["in", ["Processed"]]},
	)


def mark_offline_devices():
	"""Daily (hook): flag devices silent for >24h as Offline."""
	cutoff = add_to_date(now_datetime(), hours=-24)
	for name in frappe.get_all(
		"Biometric Device",
		filters={"status": "Active", "last_seen": ["<", cutoff]},
		pluck="name",
	):
		frappe.db.set_value("Biometric Device", name, "status", "Offline", update_modified=False)
