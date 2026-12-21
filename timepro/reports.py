"""Attendance report endpoints for the TimePro SPA."""

from datetime import timedelta

import frappe
from frappe.utils import add_days, cint, get_datetime, getdate, now_datetime, today

READ_ROLES = ("System Manager", "HR Manager", "HR User")

# Punch-window margin around shift bounds for overnight shifts
WINDOW_MARGIN = timedelta(hours=4)

WEEKDAYS = {
	"Monday": 0, "Tuesday": 1, "Wednesday": 2, "Thursday": 3,
	"Friday": 4, "Saturday": 5, "Sunday": 6,
}


def _active_employees():
	return frappe.get_all(
		"Employee",
		filters={"status": "Active"},
		fields=[
			"name", "employee_name", "department", "designation",
			"attendance_device_id", "holiday_list", "date_of_joining", "company",
		],
	)


def _checkins_between(from_dt, to_dt):
	return frappe.get_all(
		"Employee Checkin",
		filters={"time": ["between", [from_dt, to_dt]]},
		fields=["employee", "time", "log_type"],
		order_by="time",
	)


def _shift_for(employee, date):
	"""Effective Shift Type for an employee on a date (Shift Assignment or default)."""
	assignment_filters = {
		"employee": employee,
		"docstatus": 1,
		"status": "Active",
		"start_date": ("<=", date),
	}
	shift = frappe.db.get_value(
		"Shift Assignment",
		{**assignment_filters, "end_date": (">=", date)},
		"shift_type",
		order_by="start_date desc",
	) or frappe.db.get_value(
		"Shift Assignment",
		{**assignment_filters, "end_date": ("is", "not set")},
		"shift_type",
		order_by="start_date desc",
	) or frappe.db.get_value("Employee", employee, "default_shift")
	if not shift:
		return None
	return frappe.db.get_value(
		"Shift Type",
		shift,
		["name", "start_time", "end_time", "late_entry_grace_period", "early_exit_grace_period"],
		as_dict=True,
	)


def _seconds(td):
	return td.total_seconds() if td is not None else None


def _emp_day_bounds(employee, date):
	"""Absolute datetimes of the shift window covering `date` for an employee:
	(start_dt, end_dt|None, late_grace_s, early_grace_s, shift_name).
	Overnight shifts (end_time <= start_time) get end_dt on the next day."""
	key = (employee, str(getdate(date)))
	cache = getattr(frappe.local, "_timepro_bounds_cache", None)
	if cache is None:
		cache = frappe.local._timepro_bounds_cache = {}
	if key in cache:
		return cache[key]

	shift = _shift_for(employee, date)
	bounds = None
	if shift and shift.start_time is not None:
		start = _seconds(shift.start_time)
		end = _seconds(shift.end_time)
		day_start = get_datetime(f"{getdate(date)} 00:00:00")
		start_dt = day_start + timedelta(seconds=start)
		end_dt = None
		if end is not None:
			end_day = add_days(date, 1) if end <= start else date
			end_dt = get_datetime(f"{getdate(end_day)} 00:00:00") + timedelta(seconds=end)
		bounds = (
			start_dt,
			end_dt,
			cint(shift.late_entry_grace_period) * 60,
			cint(shift.early_exit_grace_period) * 60,
			shift.name,
		)
	cache[key] = bounds
	return bounds


def _holiday_lists():
	"""holiday_list -> (set of 'YYYY-MM-DD' holiday dates, weekly-off weekday)."""
	out = {}
	for hl in frappe.get_all("Holiday List", fields=["name", "weekly_off"]):
		dates = {
			str(h.holiday_date)
			for h in frappe.get_all(
				"Holiday", filters={"parent": hl.name}, fields=["holiday_date"]
			)
		}
		out[hl.name] = (dates, WEEKDAYS.get(hl.weekly_off))
	# Company default holiday lists, for employees without an explicit one
	company_default = {
		c.name: c.default_holiday_list
		for c in frappe.get_all("Company", fields=["name", "default_holiday_list"])
	}
	return out, company_default


def _is_working_day(emp, date, holiday_lists=None, company_default=None):
	"""Working day = on/after joining, not a holiday, not the weekly off —
	all per the employee's own Holiday List (or their company's default)."""
	if emp and emp.date_of_joining and getdate(date) < getdate(emp.date_of_joining):
		return False
	hl_name = (emp.holiday_list if emp else None) or (
		company_default or {}
	).get(emp.company if emp else None)
	if hl_name and holiday_lists and hl_name in holiday_lists:
		dates, weekly_off = holiday_lists[hl_name]
		if str(getdate(date)) in dates:
			return False
		if weekly_off is not None and getdate(date).weekday() == weekly_off:
			return False
		return True
	# No holiday list anywhere — Sunday off, keep prior behaviour
	return getdate(date).weekday() < 6


def _attributed_shift_day(c):
	"""Workday a punch belongs to. A punch before yesterday's overnight
	shift end (plus margin) belongs to yesterday's shift, not today."""
	day = getdate(c.time)
	prev_b = _emp_day_bounds(c.employee, add_days(day, -1))
	if (
		prev_b and prev_b[1]
		and getdate(prev_b[1]) == day
		and get_datetime(c.time) <= prev_b[1] + WINDOW_MARGIN
	):
		return add_days(day, -1)
	return day


def _typed(punches):
	"""Split punches into (ins, outs). log_type is optional on Employee
	Checkin — untyped punches are treated as IN so reports don't break."""
	ins = [p.time for p in punches if (p.log_type or "").upper() != "OUT"]
	outs = [p.time for p in punches if (p.log_type or "").upper() == "OUT"]
	return ins, outs


@frappe.whitelist()
def daily_attendance(date=None):
	"""Per-employee card for one day: first/last punch, span, status, late/early."""
	frappe.only_for(READ_ROLES)
	date = date or today()
	employees = _active_employees()

	# Overnight shifts pull punches from the next calendar day too
	bounds_by_emp = {}
	need_next_day = False
	for emp in employees:
		b = _emp_day_bounds(emp.name, date)
		bounds_by_emp[emp.name] = b
		if b and b[1] and getdate(b[1]) > getdate(date):
			need_next_day = True

	to_date = add_days(date, 1) if need_next_day else date
	checkins = _checkins_between(f"{date} 00:00:00", f"{to_date} 23:59:59")
	by_emp = {}
	for c in checkins:
		by_emp.setdefault(c.employee, []).append(c)

	attendance = {
		a.employee: a
		for a in frappe.get_all(
			"Attendance",
			filters={"attendance_date": date},
			fields=["employee", "status", "working_hours"],
		)
	}
	# Approved leave covering this date — catches employees whose Attendance
	# doc wasn't generated yet (leave attendance is marked asynchronously)
	on_leave = {
		l.employee
		for l in frappe.get_all(
			"Leave Application",
			filters={
				"docstatus": 1,
				"status": "Approved",
				"from_date": ("<=", date),
				"to_date": (">=", date),
			},
			fields=["employee"],
		)
	}

	rows = []
	for emp in employees:
		b = bounds_by_emp.get(emp.name)
		overnight = b and b[1] and getdate(b[1]) > getdate(date)
		if overnight:
			lo, hi = b[0] - WINDOW_MARGIN, b[1] + WINDOW_MARGIN
			punches = [
				p for p in by_emp.get(emp.name, [])
				if lo <= get_datetime(p.time) <= hi
			]
		else:
			punches = [
				p for p in by_emp.get(emp.name, [])
				if getdate(p.time) == getdate(date)
			]
		ins, outs = _typed(punches)
		first_in = ins[0] if ins else None
		last_out = outs[-1] if outs else (punches[-1].time if punches else None)
		span = (
			(get_datetime(last_out) - get_datetime(first_in)).total_seconds() / 3600
			if first_in and last_out
			else None
		)
		att = attendance.get(emp.name)
		late = early = False
		if b:
			start_dt, end_dt, late_grace, early_grace, _ = b
			if first_in and get_datetime(first_in) > start_dt + timedelta(seconds=late_grace):
				late = True
			if last_out and end_dt and get_datetime(last_out) < end_dt - timedelta(seconds=early_grace):
				early = True
		rows.append(
			{
				"employee": emp.name,
				"employee_name": emp.employee_name,
				"department": emp.department,
				"status": (
					att.status
					if att
					else ("Present" if punches else ("On Leave" if emp.name in on_leave else "Absent"))
				),
				"first_in": str(first_in) if first_in else None,
				"last_out": str(last_out) if last_out else None,
				"punches": len(punches),
				"work_hours": round(span, 2) if span else (att.working_hours if att else None),
				"late": late,
				"early": early,
				"shift": b[4] if b else None,
			}
		)
	return {"date": date, "rows": rows}


@frappe.whitelist()
def first_in_last_out(from_date=None, to_date=None):
	"""Daily first-IN and last-OUT punch per employee over a range."""
	frappe.only_for(READ_ROLES)
	to_date = to_date or today()
	from_date = from_date or add_days(to_date, -6)
	checkins = _checkins_between(
		f"{from_date} 00:00:00", f"{add_days(to_date, 1)} 23:59:59"
	)
	emp_names = {e.name: e.employee_name for e in _active_employees()}
	by_day = {}
	for c in checkins:
		day = _attributed_shift_day(c)
		slot = by_day.setdefault((c.employee, str(day)), {"in": [], "out": []})
		slot["out" if (c.log_type or "").upper() == "OUT" else "in"].append(c.time)
	rows = []
	for (emp, day), slot in sorted(by_day.items(), key=lambda kv: (kv[0][1], kv[0][0])):
		if str(day) > str(getdate(to_date)) or str(day) < str(getdate(from_date)):
			continue
		ins, outs = slot["in"], slot["out"]
		first = ins[0] if ins else (outs[0] if outs else None)
		last = outs[-1] if outs else (ins[-1] if ins else None)
		rows.append(
			{
				"employee": emp,
				"employee_name": emp_names.get(emp, emp),
				"date": day,
				"first_in": str(first or ""),
				"last_out": str(last or ""),
				"punches": len(ins) + len(outs),
			}
		)
	return {"from_date": from_date, "to_date": to_date, "rows": rows}


@frappe.whitelist()
def late_early_report(from_date=None, to_date=None):
	"""Late arrivals / early departures vs assigned shift window."""
	frappe.only_for(READ_ROLES)
	to_date = getdate(to_date or today())
	from_date = getdate(from_date or add_days(to_date, -6))
	checkins = _checkins_between(
		f"{from_date} 00:00:00", f"{add_days(to_date, 1)} 23:59:59"
	)
	emp_names = {e.name: e.employee_name for e in _active_employees()}
	by_emp = {}
	for c in checkins:
		by_emp.setdefault(c.employee, []).append(c)

	rows = []
	day = from_date
	while day <= to_date:
		for emp, punches in by_emp.items():
			b = _emp_day_bounds(emp, day)
			if not b:
				continue
			start_dt, end_dt, late_grace, early_grace, shift_name = b
			if end_dt and getdate(end_dt) > day:
				lo, hi = start_dt - WINDOW_MARGIN, end_dt + WINDOW_MARGIN
			else:
				lo = get_datetime(f"{day} 00:00:00")
				hi = get_datetime(f"{day} 23:59:59")
			window = [p for p in punches if lo <= get_datetime(p.time) <= hi]
			if not window:
				continue
			ins, outs = _typed(window)
			first = ins[0] if ins else window[0].time
			last = outs[-1] if outs else window[-1].time
			late_mins = early_mins = None
			delta = (get_datetime(first) - start_dt).total_seconds()
			if delta > late_grace:
				late_mins = round(delta / 60)
			if end_dt:
				delta = (end_dt - get_datetime(last)).total_seconds()
				if delta > early_grace:
					early_mins = round(delta / 60)
			if late_mins or early_mins:
				rows.append(
					{
						"employee": emp,
						"employee_name": emp_names.get(emp, emp),
						"date": str(day),
						"shift": shift_name,
						"first_in": str(first),
						"last_out": str(last),
						"late_by_min": late_mins,
						"early_by_min": early_mins,
					}
				)
		day = add_days(day, 1)
	rows.sort(key=lambda r: (r["date"], r["employee"]))
	return {"from_date": str(from_date), "to_date": str(to_date), "rows": rows}


@frappe.whitelist()
def absent_report(from_date=None, to_date=None):
	"""Days each employee has no checkin and no approved leave (working days only)."""
	frappe.only_for(READ_ROLES)
	to_date = to_date or today()
	from_date = from_date or add_days(to_date, -6)
	# Fetch one extra day: an overnight shift on to_date ends to_date+1 morning
	checkins = _checkins_between(
		f"{from_date} 00:00:00", f"{add_days(to_date, 1)} 23:59:59"
	)
	# Attribute punches to their shift-day so an overnight employee's morning
	# OUT doesn't count as presence on a day they never started a shift for
	punched = {
		(c.employee, str(_attributed_shift_day(c))) for c in checkins
	}
	leaves = {
		(l.employee, str(getdate(l.attendance_date)))
		for l in frappe.get_all(
			"Attendance",
			filters={"attendance_date": ["between", [from_date, to_date]], "status": "On Leave"},
			fields=["employee", "attendance_date"],
		)
	}
	present = {
		(a.employee, str(getdate(a.attendance_date)))
		for a in frappe.get_all(
			"Attendance",
			filters={
				"attendance_date": ["between", [from_date, to_date]],
				"status": ("in", ["Present", "Half Day", "Work From Home"]),
			},
			fields=["employee", "attendance_date"],
		)
	}
	holiday_lists, company_default = _holiday_lists()
	employees = _active_employees()
	rows = []
	day = getdate(from_date)
	end = getdate(to_date)
	while day <= end:
		for emp in employees:
			if not _is_working_day(emp, day, holiday_lists, company_default):
				continue
			key = (emp.name, str(day))
			if key not in punched and key not in leaves and key not in present:
				rows.append(
					{
						"employee": emp.name,
						"employee_name": emp.employee_name,
						"department": emp.department,
						"date": str(day),
					}
				)
		day = add_days(day, 1)
	return {"from_date": from_date, "to_date": to_date, "rows": rows}


@frappe.whitelist()
def monthly_summary(year=None, month=None):
	"""Per-employee monthly aggregates: present/absent/leave counts + work hours."""
	frappe.only_for(READ_ROLES)
	now = now_datetime()
	year, month = cint(year) or now.year, cint(month) or now.month
	from_date = f"{year}-{month:02d}-01"
	to_date = str(add_days(f"{year}-{month + 1:02d}-01" if month < 12 else f"{year + 1}-01-01", -1))

	att = frappe.get_all(
		"Attendance",
		filters={"attendance_date": ["between", [from_date, to_date]]},
		fields=["employee", "status", "working_hours"],
	)
	employees = _active_employees()
	emp_names = {e.name: e.employee_name for e in employees}
	depts = {e.name: e.department for e in employees}
	# Seed every active employee so people with no Attendance rows still show
	summary = {
		e.name: {"present": 0, "absent": 0, "on_leave": 0, "half_day": 0, "wfh": 0, "work_hours": 0.0}
		for e in employees
	}
	for a in att:
		s = summary.setdefault(
			a.employee,
			{"present": 0, "absent": 0, "on_leave": 0, "half_day": 0, "wfh": 0, "work_hours": 0.0},
		)
		key = {"Present": "present", "Absent": "absent", "On Leave": "on_leave", "Half Day": "half_day", "Work From Home": "wfh"}.get(a.status)
		if key:
			s[key] += 1
		s["work_hours"] += a.working_hours or 0
	rows = [
		{
			"employee": emp,
			"employee_name": emp_names.get(emp, emp),
			"department": depts.get(emp),
			**{k: (round(v, 2) if k == "work_hours" else v) for k, v in s.items()},
		}
		for emp, s in summary.items()
	]
	return {"year": year, "month": month, "rows": rows}
