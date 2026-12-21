<template>
	<div>
		<PageHeader title="Unregistered Transactions">
			<span class="text-xs text-gray-500">Punches whose PIN isn't mapped to an Employee</span>
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load"
			empty-text="All punches are mapped to employees." />
	</div>
</template>

<script setup>
import { Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
import { useDocList } from '../../list'

const cols = [
	{ key: 'name', label: 'ID' },
	{ key: 'pin', label: 'PIN' },
	{ key: 'device', label: 'Device' },
	{ key: 'punch_time', label: 'Punch Time' },
	{ key: 'error_message', label: 'Reason' },
]
const { rows, page, loading, pageSize, filters, load } = useDocList('ADMS Punch Log', [
	'pin', 'device', 'punch_time', 'processing_status', 'error_message',
], { orderBy: 'punch_time desc' })
filters.value = { processing_status: 'Unmapped' }
load(0)
</script>
