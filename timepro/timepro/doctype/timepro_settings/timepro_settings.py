import frappe
from frappe.model.document import Document


class TimeproSettings(Document):
	def validate(self):
		if not self.get_password("shared_secret", raise_exception=False):
			frappe.msgprint(
				"Shared Secret is empty — the /iclock and /api/method/timepro.adms "
				"endpoints accept punches from anyone who can reach the site. "
				"Set a secret and append &token=<secret> in the nginx proxy_pass "
				"(see timepro/conf/timepro-iclock.conf).",
				title="ADMS endpoint is unauthenticated",
				indicator="red",
			)
