<template>
	<div>
		<PageHeader title="First-In Last-Out">
			<input v-model="from" type="date" class="rounded border px-2 py-1.5 text-sm" />
			<input v-model="to" type="date" class="rounded border px-2 py-1.5 text-sm" />
			<Button variant="solid" :loading="loading" @click="load">Run</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" />
	</div>
</template>
<script setup>
import { ref } from 'vue'
import { call, Button, toast } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
const cols = [
	{ key: 'date', label: 'Date' }, { key: 'employee', label: 'Employee' },
	{ key: 'employee_name', label: 'Name' }, { key: 'first_in', label: 'First In' },
	{ key: 'last_out', label: 'Last Out' }, { key: 'punches', label: 'Punches' },
]
const today = new Date().toLocaleDateString('en-CA')
const from = ref(today); const to = ref(today)
const rows = ref([]); const loading = ref(false)
async function load() {
	loading.value = true
	try { rows.value = (await call('timepro.reports.first_in_last_out', { from_date: from.value, to_date: to.value }))?.rows || [] }
	catch { rows.value = []; toast.create({ title: 'Failed to load report', icon: 'alert-circle', iconClasses: 'text-red-600' }) }
	finally { loading.value = false }
}
load()
</script>
