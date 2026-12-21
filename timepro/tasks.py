"""Scheduled jobs: convert ADMS Punch Log rows into HRMS Employee Checkins."""

import frappe
from frappe.utils import add_to_date, get_datetime, now_datetime

# ZK/eSSL ATTLOG status conventions (varies by firmware; only 0/1 are trusted)
STATUS_TO_LOG_TYPE = {0: "IN", 1: "OUT"}

# Failed logs get retried this many times before being left for manual review
MAX_RETRIES = 3


def process_punch_logs():
	"""Hourly (hook): map unprocessed punch logs to Employee Checkin."""
	settings = frappe.get_cached_doc("Timepro Settings")
	if not settings.get("create_employee_checkins", 1):
		return

	# Two workers consume the "short" queue (short,default and
	# long,default,short) and pushes enqueue this job on every upload — a
	# named DB lock keeps concurrent runs from double-creating checkins.
	got_lock = frappe.db.sql("SELECT GET_LOCK('timepro_process_punch_logs', 0)")[0][0]
	if not got_lock:
		return
	try:
		_process_punch_logs()
	finally:
		frappe.db.sql("SELECT RELEASE_LOCK('timepro_process_punch_logs')")


def _process_punch_logs():
	# has_column guard: retry_count is new — a deploy that reaches the worker
	# before `bench migrate` must not kill the whole processing job.
	has_retry = frappe.db.has_column("ADMS Punch Log", "retry_count")
	logs = frappe.get_all(
		"ADMS Punch Log",
		filters={"processing_status": ["in", ["Pending", "Unmapped", "Failed"]
			if has_retry else ["Pending", "Unmapped"]]},
		fields=["name", "device", "pin", "punch_time", "punch_status",
			"processing_status"] + (["retry_count"] if has_retry else []),
		order_by="punch_time",
		limit=2000,
	)
	for log in logs:
		if log.processing_status == "Failed" and (log.retry_count or 0) >= MAX_RETRIES:
			continue
		try:
			_make_checkin(log)
		except Exception:
			traceback = frappe.get_traceback()
			frappe.log_error(traceback, "Timepro: punch log processing")
			update = {
				"processing_status": "Failed",
				"error_message": traceback[-500:],
			}
			if has_retry:
				update["retry_count"] = (log.retry_count or 0) + 1
			frappe.db.set_value(
				"ADMS Punch Log", log.name, update, update_modified=False,
			)
	if logs:
		frappe.db.commit()


def _employee_for_pin(pin):
	"""Map a device PIN to an Employee.

	Precedence preserves the original behaviour (biometric_pin first — some
	sites keep the PIN there as a custom field; this bench doesn't have the
	column, hence has_column). Relieved employees still match so their
	trailing punches aren't orphaned.
	"""
	bio = frappe.db.has_column("Employee", "biometric_pin")
	if bio:
		emp = frappe.db.get_value(
			"Employee", {"biometric_pin": pin, "status": "Active"}, "name"
		)
		if emp:
			return emp
	emp = frappe.db.get_value(
		"Employee", {"attendance_device_id": pin, "status": "Active"}, "name"
	)
	if emp:
		return emp
	if bio:
		emp = frappe.db.get_value("Employee", {"biometric_pin": pin}, "name")
		if emp:
			return emp
	return frappe.db.get_value("Employee", {"attendance_device_id": pin}, "name")


def _make_checkin(log):
	employee = _employee_for_pin(log.pin)
	if not employee:
		frappe.db.set_value(
			"ADMS Punch Log", log.name,
			{"processing_status": "Unmapped",
			 "error_message": f"No Employee with attendance_device_id={log.pin}"},
			update_modified=False,
		)
		return

	device = frappe.db.get_value(
		"Biometric Device", log.device, ["serial_number", "device_name"], as_dict=True
	)
	device_id = device.serial_number if device else None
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

	# Guard against a reprocessed/duplicated punch creating a second checkin
	# for the same employee+device+instant.
	if frappe.db.exists(
		"Employee Checkin",
		{"employee": employee, "time": punch_dt, "device_id": device_id},
	):
		frappe.db.set_value(
			"ADMS Punch Log", log.name,
			{"processing_status": "Processed",
			 "employee": employee,
			 "error_message": "Duplicate checkin skipped"},
			update_modified=False,
		)
		return

	checkin = frappe.get_doc(
		{
			"doctype": "Employee Checkin",
			"employee": employee,
			"time": punch_dt,
			"log_type": log_type,
			"device_id": device_id,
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
	"""Daily (hook): flag devices silent for >24h (or never seen for >24h
	after registration) as Offline. _touch() flips them back to Active on
	their next contact."""
	cutoff = add_to_date(now_datetime(), hours=-24)
	for d in frappe.get_all(
		"Biometric Device",
		filters={"status": "Active"},
		fields=["name", "last_seen", "creation"],
	):
		last_activity = d.last_seen or d.creation
		if last_activity and get_datetime(last_activity) < cutoff:
			frappe.db.set_value(
				"Biometric Device", d.name, "status", "Offline", update_modified=False
			)
