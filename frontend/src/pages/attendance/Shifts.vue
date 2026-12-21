<template>
	<div>
		<PageHeader title="Shifts">
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
	</div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
import { useDocList } from '../../list'

const cols = [
	{ key: 'name', label: 'Shift' },
	{ key: 'start_time', label: 'Start' },
	{ key: 'end_time', label: 'End' },
	{ key: 'late_entry_grace_period', label: 'Late Grace (min)' },
	{ key: 'early_exit_grace_period', label: 'Early Grace (min)' },
	{ key: 'enable_auto_attendance', label: 'Auto Att.' },
]
const { rows, page, loading, pageSize, load } = useDocList('Shift Type', [
	'start_time', 'end_time', 'late_entry_grace_period', 'early_exit_grace_period', 'enable_auto_attendance',
])
</script>
