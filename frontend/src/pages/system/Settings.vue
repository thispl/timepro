<template>
	<div>
		<PageHeader title="TimePro Settings">
			<Button variant="solid" :loading="saving" @click="save">Save</Button>
		</PageHeader>
		<div class="max-w-lg rounded-lg border bg-parchment p-4 text-inknight">
			<label class="mb-4 flex items-center gap-2 text-sm">
				<input v-model="form.auto_register_devices" type="checkbox" class="h-4 w-4" />
				Auto-register unknown devices
			</label>
			<label class="mb-4 flex items-center gap-2 text-sm">
				<input v-model="form.create_employee_checkins" type="checkbox" class="h-4 w-4" />
				Create Employee Checkins from punches
			</label>
			<div class="mb-4">
				<label class="mb-1 block text-xs text-gray-500">Shared secret (device auth token)</label>
				<input v-model="form.shared_secret" class="w-full rounded border px-2 py-1.5 text-sm" />
			</div>
			<div class="mb-4">
				<label class="mb-1 block text-xs text-gray-500">Log retention (days)</label>
				<input v-model.number="form.log_retention_days" type="number" class="w-full rounded border px-2 py-1.5 text-sm" />
			</div>
			<span v-if="msg" class="text-sm" :class="ok ? 'text-green-700' : 'text-red-600'">{{ msg }}</span>
		</div>
	</div>
</template>
<script setup>
import { ref } from 'vue'
import { call, Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
const form = ref({}); const saving = ref(false); const msg = ref(''); const ok = ref(true)
call('frappe.client.get', { doctype: 'Timepro Settings', name: 'Timepro Settings' }).then((d) => { form.value = d || {} })
async function save() {
	saving.value = true; msg.value = ''
	try {
		await call('frappe.client.set_value', {
			doctype: 'Timepro Settings', name: 'Timepro Settings',
			fieldname: {
				auto_register_devices: form.value.auto_register_devices ? 1 : 0,
				create_employee_checkins: form.value.create_employee_checkins ? 1 : 0,
				shared_secret: form.value.shared_secret || '',
				log_retention_days: form.value.log_retention_days || 90,
			},
		})
		msg.value = 'Saved'; ok.value = true
	} catch (e) { msg.value = 'Save failed'; ok.value = false }
	finally { saving.value = false }
}
</script>
