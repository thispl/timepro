<template>
	<div>
		<PageHeader title="Transactions (Employee Checkins)">
			<input v-model="emp" placeholder="Employee ID" class="w-40 rounded border px-2 py-1.5 text-sm" @keyup.enter="search" />
			<input v-model="date" type="date" class="rounded border px-2 py-1.5 text-sm" @change="search" />
			<Button variant="solid" :loading="loading" @click="search">Apply</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'

const cols = [
	{ key: 'employee', label: 'Employee' },
	{ key: 'time', label: 'Time' },
	{ key: 'log_type', label: 'Type' },
	{ key: 'device_id', label: 'Device' },
	{ key: 'skip_auto_attendance', label: 'Skip Auto' },
]
const emp = ref('')
const date = ref('')
const rows = ref([])
const page = ref(0)
const loading = ref(false)
const pageSize = 50

async function load(p = 0) {
	page.value = p
	loading.value = true
	const filters = []
	if (emp.value) filters.push(['employee', '=', emp.value])
	if (date.value) filters.push(['time', 'between', [`${date.value} 00:00:00`, `${date.value} 23:59:59`]])
	try {
		rows.value = await call('frappe.client.get_list', {
			doctype: 'Employee Checkin',
			fields: ['name', 'employee', 'time', 'log_type', 'device_id', 'skip_auto_attendance'],
			filters,
			order_by: 'time desc',
			limit_start: page.value * pageSize,
			limit_page_length: pageSize,
		}) || []
	} finally {
		loading.value = false
	}
}
function search() { load(0) }
load(0)
</script>
