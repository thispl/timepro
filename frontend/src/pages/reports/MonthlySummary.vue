<template>
	<div>
		<PageHeader title="Monthly Summary">
			<select v-model="month" class="rounded border px-2 py-1.5 text-sm" @change="load">
				<option v-for="m in 12" :key="m" :value="m">{{ new Date(2000, m - 1).toLocaleString('default', { month: 'long' }) }}</option>
			</select>
			<input v-model.number="year" type="number" class="w-24 rounded border px-2 py-1.5 text-sm" @change="load" />
			<Button variant="solid" :loading="loading" @click="load">Run</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" empty-text="No attendance records this month." />
	</div>
</template>
<script setup>
import { ref } from 'vue'
import { call, Button, toast } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
const cols = [
	{ key: 'employee', label: 'Employee' }, { key: 'employee_name', label: 'Name' },
	{ key: 'department', label: 'Department' }, { key: 'present', label: 'Present' },
	{ key: 'absent', label: 'Absent' }, { key: 'on_leave', label: 'Leave' },
	{ key: 'half_day', label: 'Half Day' }, { key: 'wfh', label: 'WFH' },
	{ key: 'work_hours', label: 'Hours' },
]
const now = new Date()
const month = ref(now.getMonth() + 1); const year = ref(now.getFullYear())
const rows = ref([]); const loading = ref(false)
async function load() {
	loading.value = true
	try { rows.value = (await call('timepro.reports.monthly_summary', { year: year.value, month: month.value }))?.rows || [] }
	catch { rows.value = []; toast.create({ title: 'Failed to load report', icon: 'alert-circle', iconClasses: 'text-red-600' }) }
	finally { loading.value = false }
}
load()
</script>
