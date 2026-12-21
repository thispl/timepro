<template>
	<div>
		<PageHeader title="Attendance">
			<input v-model="date" type="date" class="rounded border px-2 py-1.5 text-sm" @change="load(0)" />
			<select v-model="status" class="rounded border px-2 py-1.5 text-sm" @change="load(0)">
				<option value="">All</option>
				<option>Present</option><option>Absent</option>
				<option>On Leave</option><option>Half Day</option>
				<option>Work From Home</option>
			</select>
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
	{ key: 'attendance_date', label: 'Date' },
	{ key: 'status', label: 'Status' },
	{ key: 'shift', label: 'Shift' },
	{ key: 'in_time', label: 'In' },
	{ key: 'out_time', label: 'Out' },
	{ key: 'working_hours', label: 'Hours' },
]
const date = ref('')
const status = ref('')
const rows = ref([])
const page = ref(0)
const loading = ref(false)
const pageSize = 50

async function load(p = 0) {
	page.value = p
	loading.value = true
	const filters = {}
	if (date.value) filters.attendance_date = date.value
	if (status.value) filters.status = status.value
	try {
		rows.value = await call('frappe.client.get_list', {
			doctype: 'Attendance',
			fields: ['name', 'employee', 'attendance_date', 'status', 'shift', 'in_time', 'out_time', 'working_hours'],
			filters,
			order_by: 'attendance_date desc',
			limit_start: page.value * pageSize,
			limit_page_length: pageSize,
		}) || []
	} finally {
		loading.value = false
	}
}
load(0)
</script>
