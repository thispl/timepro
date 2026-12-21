<template>
	<div>
		<PageHeader title="Leave Types">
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
	{ key: 'leave_type_name', label: 'Type' },
	{ key: 'max_leaves_allowed', label: 'Max Days' },
	{ key: 'is_carry_forward', label: 'Carry Fwd' },
	{ key: 'is_lwp', label: 'LWP' },
	{ key: 'is_ppl', label: 'Partial' },
]
const { rows, page, loading, pageSize, load } = useDocList('Leave Type', [
	'leave_type_name', 'max_leaves_allowed', 'is_carry_forward', 'is_lwp', 'is_ppl',
])
</script>
