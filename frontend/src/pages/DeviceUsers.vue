<template>
	<div>
		<div class="mb-4 flex items-center justify-between">
			<h1 class="text-xl font-semibold">Device Users</h1>
			<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</div>
		<div class="overflow-x-auto rounded-lg border border-cobalt/50 bg-parchment text-inknight">
			<table class="w-full text-left text-sm">
				<thead class="border-b border-gold/40 bg-night2 text-xs text-mist">
					<tr>
						<th class="px-3 py-2">PIN</th><th class="px-3 py-2">Name</th>
						<th class="px-3 py-2">Device</th><th class="px-3 py-2">Privilege</th>
						<th class="px-3 py-2">Card No</th><th class="px-3 py-2">Employee</th>
						<th class="px-3 py-2">Last Synced</th>
					</tr>
				</thead>
				<tbody>
					<tr v-for="r in rows" :key="r.name" class="border-b border-cobalt/20 last:border-0">
						<td class="px-3 py-2 font-medium">{{ r.pin }}</td>
						<td class="px-3 py-2">{{ r.user_name }}</td>
						<td class="px-3 py-2">{{ r.device }}</td>
						<td class="px-3 py-2">{{ r.privilege }}</td>
						<td class="px-3 py-2">{{ r.card_no || '-' }}</td>
						<td class="px-3 py-2">{{ r.employee || '-' }}</td>
						<td class="px-3 py-2 text-xs">{{ r.last_synced || '-' }}</td>
					</tr>
					<tr v-if="!loading && !rows.length">
						<td colspan="7" class="px-3 py-4 text-center text-sm text-blueslate">No device users synced yet.</td>
					</tr>
				</tbody>
			</table>
		</div>
		<div class="mt-3 flex justify-end gap-2 text-sm">
			<Button size="sm" :disabled="page === 0" @click="load(page - 1)">← Prev</Button>
			<Button size="sm" :disabled="rows.length < pageSize" @click="load(page + 1)">Next →</Button>
		</div>
		<FormModal :open="addOpen" :title="'Add Device User'" :fields="addFields" @close="addOpen = false" @save="addSave" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, Button } from 'frappe-ui'
import FormModal from '../components/FormModal.vue'

const pageSize = 50
const page = ref(0)
const rows = ref([])
const loading = ref(false)

async function load(p) {
	page.value = p
	loading.value = true
	try {
		rows.value = await call('frappe.client.get_list', {
			doctype: 'Device User',
			fields: ['name', 'pin', 'user_name', 'device', 'privilege', 'card_no', 'employee', 'last_synced'],
			order_by: 'modified desc',
			limit_start: page.value * pageSize,
			limit_page_length: pageSize,
		}) || []
	} finally {
		loading.value = false
	}
}

load(0)

const addOpen = ref(false)
const addFields = [
	{ key: 'device', label: 'Device', type: 'link', doctype: 'Biometric Device', required: true },
	{ key: 'pin', label: 'PIN', required: true },
	{ key: 'user_name', label: 'User Name' },
	{ key: 'privilege', label: 'Privilege', type: 'select', options: ['User', 'Enroller', 'Admin'] },
	{ key: 'card_no', label: 'Card No' },
	{ key: 'employee', label: 'Employee', type: 'link', doctype: 'Employee' },
]
async function addSave(doc) {
	await call('frappe.client.insert', { doc: { doctype: 'Device User', ...doc } })
	addOpen.value = false
	load(0)
}
</script>
