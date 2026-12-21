<template>
	<div>
		<PageHeader title="Daily Attendance">
			<input v-model="date" type="date" class="rounded border px-2 py-1.5 text-sm" @change="load" />
			<Button variant="solid" :loading="loading" @click="load">Run</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading">
			<template #status="{ row }">
				<span class="rounded-full px-2 py-0.5 text-xs font-semibold" :class="{
					Present: 'bg-green-100 text-green-800', Absent: 'bg-red-100 text-red-800',
					'On Leave': 'bg-blue-100 text-blue-800', 'Half Day': 'bg-yellow-100 text-yellow-800',
				}[row.status] || 'bg-gray-100'">{{ row.status }}</span>
			</template>
			<template #flags="{ row }">
				<span v-if="row.late" class="mr-1 rounded bg-red-100 px-1.5 py-0.5 text-xs text-red-800">Late</span>
				<span v-if="row.early" class="rounded bg-orange-100 px-1.5 py-0.5 text-xs text-orange-800">Early</span>
			</template>
		</DataTable>
	</div>
</template>
<script setup>
import { ref } from 'vue'
import { call, Button, toast } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
const cols = [
	{ key: 'employee', label: 'Employee' }, { key: 'employee_name', label: 'Name' },
	{ key: 'department', label: 'Department' }, { key: 'status', label: 'Status' },
	{ key: 'first_in', label: 'First In' }, { key: 'last_out', label: 'Last Out' },
	{ key: 'punches', label: 'Punches' }, { key: 'work_hours', label: 'Hours' },
	{ key: 'flags', label: 'Flags' },
]
const date = ref(new Date().toLocaleDateString('en-CA'))
const rows = ref([]); const loading = ref(false)
async function load() {
	loading.value = true
	try { rows.value = (await call('timepro.reports.daily_attendance', { date: date.value }))?.rows || [] }
	catch { rows.value = []; toast.create({ title: 'Failed to load report', icon: 'alert-circle', iconClasses: 'text-red-600' }) }
	finally { loading.value = false }
}
load()
</script>
