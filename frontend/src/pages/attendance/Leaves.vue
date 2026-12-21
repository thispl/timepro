<template>
	<div>
		<PageHeader title="Leave Applications">
			<select v-model="status" class="rounded border px-2 py-1.5 text-sm" @change="load(0)">
				<option value="">All</option>
				<option>Open</option><option>Approved</option><option>Rejected</option><option>Cancelled</option>
			</select>
					<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load">
			<template #status="{ row }">
				<span
					class="rounded-full px-2 py-0.5 text-xs font-semibold"
					:class="{
						Open: 'bg-yellow-100 text-yellow-800',
						Approved: 'bg-green-100 text-green-800',
						Rejected: 'bg-red-100 text-red-800',
						Cancelled: 'bg-gray-200 text-gray-600',
					}[row.status] || 'bg-gray-100'"
				>{{ row.status }}</span>
			</template>
		</DataTable>
		<FormModal :open="addOpen" :title="'New Leave Application'" :fields="addFields" @close="addOpen = false" @save="addSave" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
import FormModal from '../../components/FormModal.vue'

const cols = [
	{ key: 'employee', label: 'Employee' },
	{ key: 'leave_type', label: 'Type' },
	{ key: 'from_date', label: 'From' },
	{ key: 'to_date', label: 'To' },
	{ key: 'total_leave_days', label: 'Days' },
	{ key: 'status', label: 'Status' },
]
const status = ref('')
const rows = ref([])
const page = ref(0)
const loading = ref(false)
const pageSize = 50

async function load(p = 0) {
	page.value = p
	loading.value = true
	try {
		rows.value = await call('frappe.client.get_list', {
			doctype: 'Leave Application',
			fields: ['name', 'employee', 'leave_type', 'from_date', 'to_date', 'total_leave_days', 'status'],
			filters: status.value ? { status: status.value } : {},
			order_by: 'posting_date desc',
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
	{ key: 'employee', label: 'Employee', type: 'link', doctype: 'Employee', required: true },
	{ key: 'leave_type', label: 'Leave Type', type: 'link', doctype: 'Leave Type', required: true },
	{ key: 'from_date', label: 'From Date', type: 'date', required: true },
	{ key: 'to_date', label: 'To Date', type: 'date', required: true },
	{ key: 'description', label: 'Reason' },
]
async function addSave(doc) {
	const d = await call('frappe.client.insert', { doc: { doctype: 'Leave Application', ...doc } })
	await call('frappe.client.submit', { doc: d }).catch(() => {})
	addOpen.value = false
	load(0)
}
</script>
