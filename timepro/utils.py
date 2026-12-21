import frappe


def check_app_permission():
	"""Whether the TimePro tile shows on the desk apps screen.

	Mirrors hrms's check: System Users who can read Employee get the tile;
	Website Users never do (the SPA is a desk-adjacent app, not a portal page).
	"""
	if frappe.session.user == "Administrator":
		return True

	if frappe.get_cached_value("User", frappe.session.user, "user_type") == "Website User":
		return False

	return frappe.has_permission("Employee", ptype="read")
