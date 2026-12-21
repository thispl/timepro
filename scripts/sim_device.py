#!/usr/bin/env python3
"""Virtual ZKTeco/eSSL biometric device — speaks the ADMS / iClock push
protocol (v2 dialect) exactly like real hardware:

    GET  /api/method/timepro.adms.cdata_get?SN=..&options=all&pushver=..
    POST /api/method/timepro.adms.registry?SN=..
    GET  /api/method/timepro.adms.getrequest?SN=..
    POST /api/method/timepro.adms.cdata_post?SN=..&table=ATTLOG&Stamp=..
    POST /api/method/timepro.adms.devicecmd?SN=..

On production devices hit /iclock/* — locally we call /api/method/* directly
(same handlers; nginx isn't deployed here).

Usage:
  python3 sim_device.py --site-host timepro.localhost --pin 42 --pin 7
  python3 sim_device.py --site-host timepro.localhost --scenario full
  python3 sim_device.py --site-host timepro.localhost --daemon --interval 10

Options:
  --port       upstream port the frappe app listens on (default 8001)
  --url        override base URL entirely (e.g. http://x:8099 for nginx test)
  --sn         device serial number (default SIMDEV001)
  --pin        employee device PIN(s) to punch (repeatable; default 42)
  --scenario   one-day | overnight | edge | full (default one-day)
  --daemon     keep running: poll getrequest + heartbeat punches
  --interval   seconds between polls in daemon mode (default 10)
  --token      shared_secret if the site requires it
"""

import argparse
import random
import sys
import time
import urllib.error
import urllib.parse
import urllib.request
from datetime import datetime, timedelta


class SimDevice:
	def __init__(self, base, host_header, sn, token=None):
		self.base = base.rstrip("/")
		self.host = host_header
		self.sn = sn
		self.token = token
		self.stamp = 0
		self.log(f"device {sn} up -> {base} (Host: {host_header})")

	def log(self, msg):
		print(f"[{self.sn} {datetime.now():%H:%M:%S}] {msg}", flush=True)

	def _q(self, **kw):
		q = {"SN": self.sn, **kw}
		if self.token:
			q["token"] = self.token
		return urllib.parse.urlencode(q)

	def _call(self, method, params, body=None):
		url = f"{self.base}/api/method/timepro.adms.{method}?{self._q(**params)}"
		req = urllib.request.Request(
			url,
			data=body.encode() if body is not None else None,
			headers={"Host": self.host},
			method="POST" if body is not None else "GET",
		)
		try:
			with urllib.request.urlopen(req, timeout=30) as r:
				return r.status, r.read().decode()
		except urllib.error.HTTPError as e:
			return e.code, e.read().decode()

	# ------------------------------------------------------------- protocol

	def handshake(self):
		st, body = self._call(
			"cdata_get", {"options": "all", "pushver": "2.4.1", "language": "69"}
		)
		self.log(f"handshake -> {st}")
		if "GET OPTION FROM" not in body:
			self.log(f"  !! unexpected: {body[:120]}")
			return False
		self.log(f"  options ok ({len(body)} bytes)")
		return True

	def register(self):
		st, body = self._call("registry", {"RegistryCode": ""}, body="")
		self.log(f"registry -> {st} {body.strip()[:60]}")
		return st == 200

	def push_attlog(self, rows):
		"""rows: list of (pin, 'YYYY-MM-DD HH:MM:SS', status)."""
		body = "\n".join("\t".join(str(c) for c in r) + "\t1\t0" for r in rows)
		self.stamp += 1
		st, resp = self._call(
			"cdata_post", {"table": "ATTLOG", "Stamp": self.stamp}, body=body
		)
		self.log(f"ATTLOG {len(rows)} punches -> {st} {resp.strip()}")
		return st == 200

	def poll_commands(self):
		"""getrequest -> execute command -> devicecmd ack."""
		st, body = self._call("getrequest", {})
		if st != 200 or not body.startswith("C:"):
			return False
		try:
			_, cmd_id, command = body.strip().split(":", 2)
		except ValueError:
			return False
		self.log(f"got command {cmd_id}: {command[:80]}")
		ret = "0"
		self._call(
			"devicecmd", {}, body=f"ID={cmd_id}&Return={ret}&CMD={command}"
		)
		self.log(f"  acked {cmd_id} ret={ret}")
		return True

	# ------------------------------------------------------------- scenarios

	def day_punches(self, pins, date, jitter=20):
		"""Normal day: IN ~09:00, OUT ~18:00 per pin."""
		rows = []
		for pin in pins:
			tin = datetime.strptime(f"{date} 09:00", "%Y-%m-%d %H:%M") + timedelta(
				minutes=random.randint(-jitter, jitter)
			)
			tout = datetime.strptime(f"{date} 18:00", "%Y-%m-%d %H:%M") + timedelta(
				minutes=random.randint(-jitter, jitter)
			)
			rows += [
				(pin, tin.strftime("%Y-%m-%d %H:%M:%S"), 0),
				(pin, tout.strftime("%Y-%m-%d %H:%M:%S"), 1),
			]
		return sorted(rows, key=lambda r: r[1])

	def overnight_punches(self, pin, date):
		"""22:00 -> next-day 06:00 for a night-shift employee."""
		nxt = (
			datetime.strptime(date, "%Y-%m-%d") + timedelta(days=1)
		).strftime("%Y-%m-%d")
		return [
			(pin, f"{date} 22:02:00", 0),
			(pin, f"{nxt} 06:04:00", 1),
		]

	def edge_rows(self, pin, date):
		"""Dupes, unknown pin, malformed, midnight-fence, double-punch."""
		return [
			(pin, f"{date} 09:00:00", 0),          # will dedupe on resend
			(pin, f"{date} 09:00:00", 0),          # same batch dup
			(pin, f"{date} 09:00:30", 0),          # double-punch same minute
			("UNKNOWN9", f"{date} 09:00:00", 0),   # no employee -> Unmapped
			(pin, "GARBAGE_TIME", 0),              # malformed -> skipped
			(pin, f"{date} 18:00:00", 1),
		]


def main():
	p = argparse.ArgumentParser()
	p.add_argument("--site-host", required=True, help="frappe site name (Host header)")
	p.add_argument("--port", type=int, default=8001)
	p.add_argument("--url", help="full base URL (overrides --port)")
	p.add_argument("--sn", default="SIMDEV001")
	p.add_argument("--pin", action="append", dest="pins")
	p.add_argument("--scenario", default="one-day",
		choices=["one-day", "overnight", "edge", "full"])
	p.add_argument("--daemon", action="store_true")
	p.add_argument("--interval", type=int, default=10)
	p.add_argument("--token")
	a = p.parse_args()

	base = a.url or f"http://127.0.0.1:{a.port}"
	pins = a.pins or ["42"]
	dev = SimDevice(base, a.site_host, a.sn, a.token)

	dev.handshake()
	dev.register()

	today = datetime.now().strftime("%Y-%m-%d")
	if a.scenario == "one-day":
		dev.push_attlog(dev.day_punches(pins, today))
	elif a.scenario == "overnight":
		dev.push_attlog(dev.overnight_punches(pins[0], today))
	elif a.scenario == "edge":
		dev.push_attlog(dev.edge_rows(pins[0], today))
		dev.push_attlog(dev.edge_rows(pins[0], today))  # resend -> all deduped
	elif a.scenario == "full":
		dev.push_attlog(dev.day_punches(pins, today))
		dev.push_attlog(dev.overnight_punches(pins[0], today))
		dev.push_attlog(dev.edge_rows(pins[0], today))

	for _ in range(3):
		if not dev.poll_commands():
			break

	if a.daemon:
		dev.log(f"daemon mode: heartbeat + command poll every {a.interval}s (Ctrl-C to stop)")
		try:
			while True:
				dev.poll_commands()
				dev.handshake()
				time.sleep(a.interval)
		except KeyboardInterrupt:
			dev.log("stopped")


if __name__ == "__main__":
	sys.exit(main())
