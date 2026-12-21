<template>
	<div>
		<PageHeader title="Schedules (Shift Assignments)">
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
	{ key: 'employee', label: 'Employee' },
	{ key: 'shift_type', label: 'Shift' },
	{ key: 'start_date', label: 'From' },
	{ key: 'end_date', label: 'To' },
	{ key: 'status', label: 'Status' },
]
const { rows, page, loading, pageSize, load } = useDocList('Shift Assignment', [
	'employee', 'shift_type', 'start_date', 'end_date', 'status',
], { orderBy: 'start_date desc' })
</script>
