"""End-to-end pipeline check — simulates a biometric device over HTTP and
verifies the whole chain:

    device POST -> ADMS Punch Log -> Employee Checkin
        -> HRMS auto-attendance -> Attendance -> (payroll-readable)

Run:  bench --site <site> execute timepro.e2e_test.run
      bench --site <site> execute timepro.e2e_test.run --kwargs "{'keep': True}"
"""

import json
import urllib.request

import frappe
from frappe.utils import add_days, get_datetime, now_datetime, today

SN = "E2E-SIM-DEVICE"
PIN = "9999"
# resolved at runtime from attendance_device_id
SHIFT_NAME = "E2E Day Shift"

_results = []


def check(label, ok, detail=""):
	_results.append((label, ok, detail))
	print(f"{'PASS' if ok else 'FAIL'}  {label}" + (f"  ({detail})" if detail else ""))
	return ok


def _api(method, params=None, body=None):
	"""HTTP call straight to gunicorn — exercises the real request path
	(including guest access) the same way the device/nginx does."""
	port = frappe.get_conf().get("webserver_port") or 8001
	url = f"http://127.0.0.1:{port}/api/method/{method}"
	if params:
		url += "?" + "&".join(f"{k}={v}" for k, v in params.items())
	req = urllib.request.Request(
		url, data=body.encode() if body else None,
		headers={"Host": frappe.local.site},
		method="POST" if body else "GET",
	)
	try:
		with urllib.request.urlopen(req, timeout=30) as r:
			return r.status, r.read().decode()
	except urllib.error.HTTPError as e:
		return e.code, e.read().decode()


def _seed():
	"""Minimal master data the pipeline needs. Returns the employee name."""
	if not frappe.db.exists("Shift Type", SHIFT_NAME):
		frappe.get_doc(
			{
				"doctype": "Shift Type",
				"name": SHIFT_NAME,
				"start_time": "08:00:00",
				"end_time": "18:00:00",
				"enable_auto_attendance": 1,
				"determine_check_in_and_check_out": "Strictly based on Log Type in Employee Checkin",
				"working_hours_calculation_based_on": "First Check-in and Last Check-out",
				"begin_check_in_before_shift_start_time": 120,
				"allow_check_out_after_shift_end_time": 120,
				"process_attendance_after": today(),
				"last_sync_of_checkin": add_days(today(), 1) + " 23:59:59",
			}
		).insert(ignore_permissions=True)
	emp = frappe.db.get_value("Employee", {"attendance_device_id": PIN}, "name")
	if not emp:
		emp = frappe.get_doc(
			{
				"doctype": "Employee",
				"first_name": "E2E",
				"last_name": "Test",
				"gender": "Male",
				"date_of_birth": "1990-01-01",
				"date_of_joining": "2020-01-01",
				"company": frappe.defaults.get_user_default("Company")
				or frappe.db.get_value("Company", {}, "name"),
				"status": "Active",
				"attendance_device_id": PIN,
				"default_shift": SHIFT_NAME,
			}
		).insert(ignore_permissions=True).name
	frappe.db.commit()
	return emp


def _cleanup(emp):
	for dt, f in [
		("Employee Checkin", {"employee": emp}),
		("Attendance", {"employee": emp}),
		("ADMS Punch Log", {"device": SN}),
		("Device Command", {"device": SN}),
		("Device User", {"device": SN}),
	]:
		frappe.db.delete(dt, f)
	for dt, name in [
		("Employee", emp),
		("Biometric Device", SN),
		("Shift Type", SHIFT_NAME),
	]:
		if frappe.db.exists(dt, name):
			frappe.delete_doc(dt, name, force=True, ignore_permissions=True)
	frappe.db.commit()


def run(keep=False):
	print(f"\n=== TimePro E2E on {frappe.local.site} ===\n")
	emp = _seed()
	punches = [
		(PIN, f"{today()} 09:05:00", 0),   # IN
		(PIN, f"{today()} 18:10:00", 1),   # OUT
		("4242", f"{today()} 09:00:00", 0),  # unknown PIN -> Unmapped
	]
	try:
		# -- stage 1: handshake (auto-registers device)
		st, body = _api(
			"timepro.adms.cdata_get", {"SN": SN, "options": "all", "pushver": "2.4.1"}
		)
		check("handshake returns options", st == 200 and "GET OPTION FROM" in body, f"{st}")
		check("device auto-registered", bool(frappe.db.exists("Biometric Device", SN)))

		# -- stage 2: ATTLOG upload
		body_rows = "\n".join("\t".join(str(c) for c in p) + "\t1\t0" for p in punches)
		st, resp = _api(
			"timepro.adms.cdata_post",
			{"SN": SN, "table": "ATTLOG", "Stamp": "1"},
			body=body_rows,
		)
		check("ATTLOG accepted", st == 200 and resp.strip() == "OK: 3", resp.strip())

		n = frappe.db.count("ADMS Punch Log", {"device": SN})
		check("3 punch logs stored", n == 3, str(n))

		# -- stage 3: dedup on resend
		st, resp = _api(
			"timepro.adms.cdata_post",
			{"SN": SN, "table": "ATTLOG", "Stamp": "2"},
			body=body_rows,
		)
		check("resend deduped", st == 200 and resp.strip() == "OK: 0", resp.strip())

		# -- stage 4: malformed row doesn't poison the batch
		st, resp = _api(
			"timepro.adms.cdata_post",
			{"SN": SN, "table": "ATTLOG", "Stamp": "3"},
			body=f"{PIN}\tNOT_A_DATE\t0\t1\t0\n{PIN}\t{today()} 12:00:00\t0\t1\t0",
		)
		check(
			"bad row skipped, good row kept",
			st == 200 and resp.strip() == "OK: 1",
			resp.strip(),
		)

		# -- stage 5: punches -> checkins (enqueue may have run already)
		from timepro.tasks import process_punch_logs

		process_punch_logs()
		statuses = frappe.get_all(
			"ADMS Punch Log",
			filters={"device": SN},
			fields=["processing_status"],
			pluck="processing_status",
		)
		check(
			"3 Processed + 1 Unmapped",
			statuses.count("Processed") == 3 and statuses.count("Unmapped") == 1,
			str(statuses),
		)
		checkins = frappe.get_all(
			"Employee Checkin",
			filters={"employee": emp},
			fields=["time", "log_type"],
			order_by="time",
		)
		check("3 checkins created", len(checkins) == 3, str(len(checkins)))
		check(
			"IN/OUT typed correctly",
			[c.log_type for c in checkins] == ["IN", "OUT", "IN"],
			str([c.log_type for c in checkins]),
		)

		# -- stage 6: HRMS auto-attendance -> Attendance doc (payroll input)
		frappe.db.set_value(
			"Shift Type", SHIFT_NAME,
			{"last_sync_of_checkin": now_datetime(), "process_attendance_after": today()},
		)
		frappe.db.commit()
		frappe.call(
			"hrms.hr.doctype.shift_type.shift_type.process_auto_attendance_for_all_shifts"
		)
		att = frappe.db.get_value(
			"Attendance",
			{"employee": emp, "attendance_date": today(), "docstatus": 1},
			["name", "status", "working_hours"],
			as_dict=True,
		)
		check(
			"Attendance doc marked",
			bool(att) and att.status == "Present",
			str(att) if att else "none",
		)
		if att:
			check(
				"working hours plausible",
				att.working_hours and att.working_hours > 8,
				str(att.working_hours),
			)

		# -- stage 7: reports read the data
		daily = frappe.call("timepro.reports.daily_attendance", date=today())
		row = next((r for r in daily["rows"] if r["employee"] == emp), None)
		check(
			"daily report shows employee",
			bool(row) and row["status"] == "Present" and row["punches"] >= 2,
			str(row) if row else "missing",
		)

		# -- stage 8: unauthenticated api access is denied
		st, _ = _api("timepro.reports.daily_attendance")
		check("guest report access denied", st == 403, str(st))
	finally:
		if not keep:
			_cleanup(emp)
			print("\n(cleanup done — pass keep=True to leave test data)")

	failed = [r for r in _results if not r[1]]
	print(f"\n=== {len(_results) - len(failed)}/{len(_results)} checks passed ===\n")
	if failed:
		frappe.throw(f"{len(failed)} E2E checks failed")
	return {"passed": len(_results) - len(failed), "failed": len(failed)}
