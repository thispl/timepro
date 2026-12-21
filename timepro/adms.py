"""ADMS / iClock push-protocol endpoint for ZKTeco & eSSL devices.

Devices are configured (PhoneSetup / ADMS) with the server IP + port only;
they append fixed paths themselves:

    GET  /iclock/cdata?SN=..&options=all&pushver=..   handshake / option fetch
    GET  /iclock/getrequest?SN=..                     command pull
    POST /iclock/cdata?SN=..&table=ATTLOG&Stamp=..    punch log upload
    POST /iclock/cdata?SN=..&table=OPERLOG            operation log upload
    POST /iclock/devicecmd?SN=..                      command result
    POST /iclock/registry?SN=..&RegistryCode=..       registration

Map /iclock/* to these methods with the nginx snippet in timepro/conf/.
All replies MUST be text/plain — a non-OK/timeout reply makes the device
buffer and resend, so handlers stay light and enqueue heavy work.
"""

import hashlib
import hmac

import frappe
from frappe.utils import add_to_date, cint, get_datetime, now_datetime
from werkzeug.wrappers import Response


def _plain(text, status=200):
	# Devices require a bare text/plain body — no JSON wrapper, no
	# Content-Disposition. frappe.api passes a Response through untouched.
	return Response(text, status=status, mimetype="text/plain; charset=utf-8")


def _settings():
	return frappe.get_cached_doc("Timepro Settings")


def _queue_time_sync(device):
	"""Device RTC loses time on power cut (bad RTC battery) — re-sync on
	reconnect and on punch-time drift. Sets system clock then writes RTC."""
	pending = frappe.db.exists(
		"Device Command",
		{
			"device": device,
			"status": ("in", ("Queued", "Sent")),
			"command": ("like", "Shell%"),
		},
	)
	if pending:
		return
	stamp = add_to_date(now_datetime(), seconds=8).strftime("%Y-%m-%d %H:%M:%S")
	for cmd in (f'Shell date -s "{stamp}"', "Shell hwclock -w"):
		frappe.get_doc(
			{"doctype": "Device Command", "device": device, "command": cmd}
		).insert(ignore_permissions=True)


def _check_token(sn):
	"""Optional shared secret: devices are pointed at .../cdata?SN=x&token=y."""
	secret = _settings().get("shared_secret")
	if secret and not hmac.compare_digest(
		str(secret), str(frappe.form_dict.get("token") or "")
	):
		return _plain("ERROR: auth\r\n", status=403)
	return None


def _get_device(sn, create=True):
	device = frappe.db.get_value(
		"Biometric Device", {"serial_number": sn}, "name"
	)
	if device:
		return device
	if not (create and cint(_settings().auto_register_devices)):
		return None
	doc = frappe.get_doc(
		{
			"doctype": "Biometric Device",
			"serial_number": sn,
			"device_name": sn,
			"status": "Active",
		}
	).insert(ignore_permissions=True)
	frappe.db.commit()
	return doc.name


def _touch(sn, device_name=None, push_version=None):
	values = {
		"last_seen": now_datetime(),
		"last_known_ip": frappe.local.request_ip,
	}
	if push_version:
		values["push_version"] = push_version
	frappe.db.set_value(
		"Biometric Device", device_name or sn, values, update_modified=False
	)
	# mark_offline_devices flags devices silent >24h — a device that talks to
	# us again is by definition back online (Disabled devices stay Disabled).
	frappe.db.sql(
		"UPDATE `tabBiometric Device` SET status='Active' "
		"WHERE name=%s AND status='Offline'",
		device_name or sn,
	)


def _dialect(push_version=None, device=None):
	"""ZKTeco push protocol has two generations: v2 (ATTLOG/OPERLOG tables,
	Registry=OK) and v3 (rtlog/tabledata tables, RegistryCode=, /iclock/push)."""
	pv = push_version or (
		frappe.db.get_value("Biometric Device", device, "push_version") if device else ""
	) or ""
	return "3" if pv.startswith("3") else "2"


# ---------------------------------------------------------------- handshake

@frappe.whitelist(allow_guest=True, methods=["GET"])
def cdata_get():
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn)
	if not device:
		return _plain("ERROR: unknown device\r\n")

	push_ver = frappe.form_dict.get("pushver", "")
	_touch(sn, device, push_version=push_ver or None)
	frappe.db.commit()  # GET requests are rolled back unless committed here

	if frappe.form_dict.get("options") == "all":
		if push_ver.startswith("3") or (
			not push_ver and _dialect(device=device) == "3"
		):
			return _plain(_options_v3(sn))
		return _plain(_options_v2(sn, device))
	return _plain("OK\r\n")


def _options_v2(sn, device=None):
	# v2 exchange — PushOptionsFlag=1 devices require the PushOptions/ServerVer
	# lines or they re-handshake forever. We echo back the last ATTLOG stamp
	# the device acknowledged so it resumes where it left off instead of
	# re-uploading its entire log buffer on every reconnect.
	# has_column guard: attlog_stamp is new — a deploy that reaches gunicorn
	# before `bench migrate` must not 500 the device handshake.
	stamp = (
		frappe.db.get_value("Biometric Device", device, "attlog_stamp")
		if device and frappe.db.has_column("Biometric Device", "attlog_stamp")
		else None
	) or 0
	return (
		f"GET OPTION FROM: {sn}\r\n"
		f"Stamp={stamp}\r\n"
		"OpStamp=0\r\n"
		f"ATTLOGStamp={stamp}\r\n"
		"OPERLOGStamp=0\r\n"
		"ATTPHOTOStamp=0\r\n"
		"BIODATAStamp=0\r\n"
		"ErrorDelay=30\r\n"
		"Delay=10\r\n"
		"TransTimes=00:00;14:05\r\n"
		"TransInterval=1\r\n"
		"TransFlag=111111111111\r\n"
		"TimeZone=0000000000\r\n"
		"Realtime=1\r\n"
		"Encrypt=NONE\r\n"
		"ServerVer=1.0.0\r\n"
		"PushProtVer=2.4.1\r\n"
		"PushOptions=RegDeviceType,FingerFunOn,FaceFunOn,FPVersion,FaceVersion,"
		"NetworkType,HardwareId3,HardwareId5,HardwareId56,"
		"LicenseStatus3,LicenseStatus5,LicenseStatus56\r\n"
	)


def _options_v3(sn):
	# v3 exchange (pushver >= 3.x) — \n separated, different key set.
	return "\n".join(
		[
			f"GET OPTION FROM: {sn}",
			"ServerVer=3.1.2",
			"PushProtVer=3.1.2",
			"Encrypt=0",
			"SupportPing=1",
			"PushOptionsFlag=1",
			"MaxPostSize=1048576",
			"MultiBioDataSupport=0:1:1:0:0:0:0:1:1:1:1",
			"MultiBioPhotoSupport=0:0:0:0:0:0:0:0:0:1:0",
			"TimeZone=7",
			"TransTimes=00:00;14:05",
			"TransInterval=1",
			"ErrorDelay=60",
			"Delay=10",
			"Realtime=1",
			"Stamp=0",
			"OpStamp=0",
			"PhotoStamp=0",
			"",
		]
	)


@frappe.whitelist(allow_guest=True, methods=["GET"])
def getrequest():
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn, create=False)
	if not device:
		return _plain("ERROR: unknown device\r\n")
	_touch(sn, device)
	# GET writes roll back unless committed — last_seen/status restore would
	# be lost whenever no command is pending (the common case).
	frappe.db.commit()

	cmd = frappe.db.get_value(
		"Device Command",
		{"device": device, "status": "Queued"},
		["name", "command"],
		as_dict=True,
		order_by="creation",
	)
	if not cmd:
		# A command lost in transit stays "Sent" forever (the device never
		# saw it, so it never ACKs). Re-offer stale Sent commands.
		cmd = frappe.db.get_value(
			"Device Command",
			{
				"device": device,
				"status": "Sent",
				"sent_at": ("<", add_to_date(now_datetime(), minutes=-5)),
			},
			["name", "command"],
			as_dict=True,
			order_by="creation",
		)
		if cmd:
			return _plain(f"C:{cmd.name}:{cmd.command}\r\n")
		return _plain("OK\r\n")
	frappe.db.set_value(
		"Device Command", cmd.name,
		{"status": "Sent", "sent_at": now_datetime()},
		update_modified=False,
	)
	frappe.db.commit()  # GET writes roll back otherwise -> command resent every poll
	return _plain(f"C:{cmd.name}:{cmd.command}\r\n")


# ------------------------------------------------------------------- pushes

@frappe.whitelist(allow_guest=True, methods=["POST"])
def cdata_post():
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn)
	if not device:
		return _plain("ERROR: unknown device\r\n")
	_touch(sn, device)

	table = (frappe.form_dict.get("table") or "").upper()
	body = frappe.request.get_data(as_text=True) or ""
	if table in ("ATTLOG", "RTLOG"):
		inserted = (
			_store_rtlog(device, sn, body)
			if table == "RTLOG"
			else _store_attlog(device, sn, body)
		)
		# Remember the device's upload position so the next handshake echoes
		# it back and the device only sends newer records (see _options_v2).
		stamp = frappe.form_dict.get("Stamp")
		if stamp and frappe.db.has_column("Biometric Device", "attlog_stamp"):
			frappe.db.set_value(
				"Biometric Device", device, "attlog_stamp", stamp, update_modified=False
			)
		frappe.db.commit()
		if inserted:
			frappe.enqueue(
				"timepro.tasks.process_punch_logs",
				queue="short",
				deduplicate=True,
				job_id="timepro_process_punch_logs",
			)
		return _plain(f"OK: {inserted}\r\n")
	if table == "OPERLOG":
		_store_operlog(device, body)
		frappe.db.commit()
		return _plain("OK\r\n")
	if table in ("OPTIONS", "DEVICEINFO") or table == "":
		_store_device_info(device, body)
		frappe.db.commit()
		return _plain("OK\r\n")
	if table == "USERINFO":
		frappe.db.commit()
		return _plain("OK\r\n")
	# FP / BIODATA / BIOPHOTO uploads — accept and ignore for now
	return _plain("OK\r\n")


@frappe.whitelist(allow_guest=True, methods=["GET", "POST"])
def querydata():
	"""v3 pushes query results here: /iclock/querydata?type=tabledata&tablename=user."""
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn, create=False)
	if not device:
		return _plain("ERROR: unknown device\r\n")
	_touch(sn, device)

	tablename = frappe.form_dict.get("tablename", "")
	body = frappe.request.get_data(as_text=True) or ""
	if tablename == "user":
		count = _store_device_users(device, body)
		total = cint(frappe.form_dict.get("count")) or count
		frappe.db.set_value(
			"Biometric Device", device, "user_count", total, update_modified=False
		)
		frappe.db.commit()
		return _plain("OK\n")
	frappe.db.commit()
	return _plain("OK\n")


@frappe.whitelist(allow_guest=True, methods=["POST"])
def devicecmd():
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn, create=False)
	if not device:
		return _plain("ERROR: unknown device\r\n")
	_touch(sn, device)

	# body: ID=<name>&Return=<code>&CMD=<command>
	body = frappe.request.get_data(as_text=True) or ""
	parts = dict(
		p.split("=", 1) for p in body.replace("&", "\n").splitlines() if "=" in p
	)
	cmd_name = parts.get("ID")
	if cmd_name and frappe.db.exists("Device Command", cmd_name):
		# Return < 0 = error; >= 0 = ok (DATA QUERY returns the record count)
		return_code = cint(parts.get("Return"))
		frappe.db.set_value(
			"Device Command",
			cmd_name,
			{
				"status": "Failed" if return_code < 0 else "Executed",
				"return_code": parts.get("Return"),
				"response": parts.get("CMD", ""),
				"executed_at": now_datetime(),
			},
			update_modified=False,
		)
	frappe.db.commit()
	return _plain("OK\r\n")


@frappe.whitelist(allow_guest=True, methods=["POST"])
def registry():
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn)
	if not device:
		return _plain("ERROR: unknown device\r\n")
	_touch(sn, device, push_version=frappe.form_dict.get("pushver") or None)
	# registry fires on every reconnect/power-on — re-sync the RTC, which
	# loses its time whenever the device loses power.
	_queue_time_sync(device)
	frappe.db.commit()

	if _dialect(device=device) == "3":
		code = frappe.db.get_value("Biometric Device", device, "registry_code")
		if not code:
			code = frappe.generate_hash(length=10)
			frappe.db.set_value(
				"Biometric Device", device, "registry_code", code, update_modified=False
			)
			frappe.db.commit()
		return _plain(f"RegistryCode={code}\n")
	return _plain("Registry=OK\r\n")


@frappe.whitelist(allow_guest=True, methods=["POST"])
def push():
	"""POST /iclock/push — push-protocol v3 session/config handshake."""
	sn = frappe.form_dict.get("SN")
	if not sn:
		return _plain("ERROR\r\n")
	resp = _check_token(sn)
	if resp is not None:
		return resp
	device = _get_device(sn, create=False)
	if not device:
		return _plain("ERROR: unknown device\r\n")
	_touch(sn, device)
	frappe.db.commit()
	return _plain(
		"\n".join(
			[
				"ServerVer=3.1.2",
				"ServerName=TimePro",
				"PushVersion=3.1.2",
				"ErrorDelay=60",
				"RequestDelay=2",
				"TransInterval=2",
				"TransTables=User Transaction",
				"Realtime=1",
				"SessionID=1111",
				"TimeoutSec=10",
				"BioPhotoFun=1",
				"BioDataFun=1",
				"MultiBioDataSupport=0:1:1:0:0:0:0:1:1:1",
				"MultiBioPhotoSupport=0:0:0:0:0:0:0:0:0:1",
				"",
			]
		)
	)


# ------------------------------------------------------------------ parsers

def _insert_punch(fields):
	"""Insert one ADMS Punch Log. A single malformed row (bad timestamp etc.)
	must not 500 the whole upload — the device would resend the same poisoned
	batch forever and newer punches would never arrive."""
	try:
		frappe.get_doc(fields).insert(ignore_permissions=True)
	except Exception:
		frappe.log_error(
			f"bad punch row: {fields.get('pin')} {fields.get('punch_time')}",
			"Timepro: punch row skipped",
		)
		return False
	return True


def _store_attlog(device, sn, body):
	"""ATTLOG rows: PIN<TAB>YYYY-MM-DD HH:MM:SS<TAB>Status<TAB>Verify<TAB>Workcode[..]"""
	inserted = 0
	for line in body.splitlines():
		cols = line.split("\t")
		if len(cols) < 2 or not cols[0].strip():
			continue
		key = hashlib.sha1(
			f"{sn}|{cols[0].strip()}|{cols[1].strip()}|{cols[2] if len(cols) > 2 else ''}".encode()
		).hexdigest()
		if frappe.db.exists("ADMS Punch Log", {"log_key": key}):
			continue
		inserted += _insert_punch(
			{
				"doctype": "ADMS Punch Log",
				"device": device,
				"pin": cols[0].strip(),
				"punch_time": cols[1].strip(),
				"punch_status": cint(cols[2]) if len(cols) > 2 else 0,
				"verify_mode": cint(cols[3]) if len(cols) > 3 else 0,
				"work_code": cols[4].strip() if len(cols) > 4 else "",
				"log_key": key,
			}
		)
	return inserted


def _store_rtlog(device, sn, body):
	"""Push-v3 rtlog rows are tab-separated key=value pairs, e.g.:
	time=2026-11-29 20:21:28	pin=5	event=3	inoutstatus=0	verifytype=15	index=9243	...
	"""
	inserted = 0
	for line in body.splitlines():
		if "=" not in line:
			continue
		kv = dict(
			p.split("=", 1) for p in line.split("\t") if "=" in p
		)
		pin, punch_time = kv.get("pin"), kv.get("time")
		if not pin or not punch_time:
			continue
		index = kv.get("index") or ""
		key = hashlib.sha1(f"{sn}|rtlog|{index or pin + punch_time}".encode()).hexdigest()
		if frappe.db.exists("ADMS Punch Log", {"log_key": key}):
			continue
		inserted += _insert_punch(
			{
				"doctype": "ADMS Punch Log",
				"device": device,
				"pin": pin,
				"punch_time": punch_time,
				"punch_status": cint(kv.get("inoutstatus")),
				"verify_mode": cint(kv.get("verifytype")),
				"work_code": kv.get("event", ""),
				"log_key": key,
			}
		)
		# Clock-drift watchdog: a realtime punch arriving >2min off server
		# time means the device clock is wrong — queue a time sync.
		try:
			drift = (now_datetime() - get_datetime(punch_time)).total_seconds()
			if abs(drift) > 120:
				_queue_time_sync(device)
		except Exception:
			pass
	return inserted


def _store_device_info(device, body):
	"""Device pushes `table=options` (key=value / comma) in reply to
	`GET OPTIONS`/`INFO` commands. Persist what we recognise."""
	kv = {}
	for sep in ("\n", ","):
		for pair in body.splitlines() if sep == "\n" else body.split(","):
			if "=" in pair:
				k, v = pair.strip().split("=", 1)
				kv[k.lstrip("~")] = v.strip()
	if not kv:
		return
	fields = {}
	mapping = {
		"DeviceName": "device_name",
		"FWVersion": "firmware_version",
		"UserCount": "user_count",
		"~UserCount": "user_count",
		"AttLogCount": "attlog_count",
		"TransactionCount": "attlog_count",
	}
	for k, f in mapping.items():
		if kv.get(k) not in (None, ""):
			fields[f] = cint(kv[k]) if f.endswith("_count") else kv[k]
	if fields:
		frappe.db.set_value("Biometric Device", device, fields, update_modified=False)


def _store_device_users(device, body):
	"""v3 tabledata user rows:
	user=<i>\tCardNo=\tPin=<pin>\tPassword=\tGroup=\tStarttime=0\tEndtime=0\tName=<n>\tPrivilege=<p>...
	"""
	count = 0
	for line in body.splitlines():
		if not line.startswith("user"):
			continue
		kv = dict(p.split("=", 1) for p in line.split("\t") if "=" in p)
		pin = kv.get("pin") or kv.get("Pin")
		if not pin:
			continue
		# biometric_pin first — sites may keep the PIN in that custom field
		# (this bench lacks the column; has_column guards that). Relieved
		# employees are matched too so their trailing punches aren't orphaned.
		employee = None
		bio = frappe.db.has_column("Employee", "biometric_pin")
		if bio:
			employee = frappe.db.get_value(
				"Employee", {"biometric_pin": pin, "status": "Active"}, "name"
			)
		employee = employee or frappe.db.get_value(
			"Employee", {"attendance_device_id": pin, "status": "Active"}, "name"
		) or (
			frappe.db.get_value("Employee", {"biometric_pin": pin}, "name") if bio else None
		) or frappe.db.get_value("Employee", {"attendance_device_id": pin}, "name")
		fields = {
			"doctype": "Device User",
			"device": device,
			"pin": pin,
			"user_name": kv.get("name") or kv.get("Name") or "",
			"privilege": cint(kv.get("privilege") or kv.get("Privilege")),
			"card_no": kv.get("cardno") or kv.get("CardNo") or "",
			"group_id": kv.get("group") or kv.get("Group") or "",
			"employee": employee,
			"last_synced": now_datetime(),
		}
		existing = frappe.db.exists("Device User", {"device": device, "pin": pin})
		if existing:
			doc = frappe.get_doc("Device User", existing)
		else:
			doc = frappe.get_doc(fields)
			doc.insert(ignore_permissions=True)
			count += 1
			continue
		doc.update(fields)
		doc.save(ignore_permissions=True)
		count += 1
	return count


def _store_operlog(device, body):
	"""Device reports enrolments/uploads via OPERLOG; keep as command log notes."""
	for line in body.splitlines():
		if line.strip():
			frappe.get_doc(
				{
					"doctype": "Device Command",
					"device": device,
					"command": "OPERLOG",
					"status": "Executed",
					"response": line[:140],
				}
			).insert(ignore_permissions=True)
