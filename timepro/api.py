"""Desk API for the Timepro Devices management page."""

import frappe
from frappe.utils import now_datetime, today

DEVICE_COMMANDS = {
	"check": "CHECK",
	"info": "INFO",
	"get_users_v3": "DATA QUERY tablename=user,fielddesc=*,filter=*",
	"get_users_v2": "DATA QUERY USERINFO",
	"get_options": (
		"GET OPTIONS ~SerialNumber,~DeviceName,FWVersion,Platform,IPAddress,"
		"MACAddress,~MaxUserCount,~MaxAttLogCount,UserCount,AttLogCount"
	),
	"reboot": "REBOOT",
	"clear_log": "CLEAR LOG",
}


@frappe.whitelist()
def devices_overview():
	devices = frappe.get_all(
		"Biometric Device",
		fields=[
			"name", "serial_number", "device_name", "status", "device_model",
			"firmware_version", "push_version", "last_seen", "last_known_ip",
			"location", "company", "user_count", "attlog_count",
		],
		order_by="name",
	)
	for d in devices:
		stats = frappe.db.sql(
			"""select max(punch_time) last_punch,
				sum(date(punch_time)=%s) today_punches,
				count(*) total_punches
			from `tabADMS Punch Log` where device=%s""",
			(today(), d.name), as_dict=1,
		)[0]
		d.update(stats)
		d["queued_commands"] = frappe.db.count(
			"Device Command", {"device": d.name, "status": "Queued"}
		)
		d["unmapped_punches"] = frappe.db.count(
			"ADMS Punch Log", {"device": d.name, "processing_status": "Unmapped"}
		)
	return devices


@frappe.whitelist()
def command_history(device=None, limit=50):
	filters = {"device": device} if device else {}
	return frappe.get_all(
		"Device Command",
		filters=filters,
		fields=["name", "device", "command", "status", "return_code",
			"sent_at", "executed_at", "response", "modified"],
		order_by="modified desc",
		limit=int(limit),
	)


@frappe.whitelist()
def queue_command(device, command):
	"""Queue a raw iClock command; device picks it up on the next getrequest
	poll (every ~2s)."""
	if not frappe.db.exists("Biometric Device", device):
		frappe.throw("Unknown device")
	doc = frappe.get_doc(
		{"doctype": "Device Command", "device": device, "command": command}
	).insert(ignore_permissions=True)
	return doc.name


@frappe.whitelist()
def queue_preset(device, preset):
	if preset not in DEVICE_COMMANDS:
		frappe.throw(f"Unknown preset: {preset}")
	return queue_command(device, DEVICE_COMMANDS[preset])


@frappe.whitelist()
def sync_time(device):
	"""Set device clock to server time. The display/attendance clock is the RTC,
	so we must set system time then write it to the RTC (busybox hwclock)."""
	stamp = now_datetime().strftime("%Y-%m-%d %H:%M:%S")
	queue_command(device, f'Shell date -s "{stamp}"')
	return queue_command(device, "Shell hwclock -w")
