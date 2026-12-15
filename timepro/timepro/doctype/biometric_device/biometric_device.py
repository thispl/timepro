import frappe
from frappe.model.document import Document


class BiometricDevice(Document):
	def validate(self):
		if not self.device_name:
			self.device_name = self.serial_number

	@frappe.whitelist()
	def queue_command(self, command):
		cmd = frappe.get_doc(
			{"doctype": "Device Command", "device": self.name, "command": command}
		).insert()
		return cmd.name
