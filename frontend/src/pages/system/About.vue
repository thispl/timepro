<template>
	<div>
		<PageHeader title="About" />
		<div class="max-w-lg rounded-lg border bg-parchment p-6 text-inknight">
			<div class="text-lg font-bold">TimePro</div>
			<div class="mt-2 text-sm text-gray-600">
				ADMS / iClock biometric attendance bridge for ZKTeco & eSSL devices,
				integrated with Frappe HRMS.
			</div>
			<div class="mt-4 text-sm">
				<div>App version: 0.0.1</div>
				<div>Frappe: {{ version }}</div>
			</div>
		</div>
	</div>
</template>
<script setup>
import { ref } from 'vue'
import { call } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
const version = ref('')
call('frappe.get_app_versions', {}).then((r) => { version.value = r?.frappe || '' }).catch(() => {})
</script>
