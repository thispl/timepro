<template>
	<div>
		<PageHeader title="Users">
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
	{ key: 'name', label: 'Email' }, { key: 'full_name', label: 'Name' },
	{ key: 'user_type', label: 'Type' }, { key: 'enabled', label: 'Enabled' },
	{ key: 'last_login', label: 'Last Login' },
]
const { rows, page, loading, pageSize, load } = useDocList('User', [
	'full_name', 'user_type', 'enabled', 'last_login',
], { orderBy: 'creation desc' })
</script>
