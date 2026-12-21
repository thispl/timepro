<template>
	<div>
		<PageHeader title="Holiday Locations">
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
					<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
		<FormModal :open="addOpen" :title="'Add Holiday List'" :fields="addFields" @close="addOpen = false" @save="addSave" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
import FormModal from '../../components/FormModal.vue'
import { useDocList } from '../../list'

const cols = [
	{ key: 'name', label: 'Holiday List' },
	{ key: 'from_date', label: 'From' },
	{ key: 'to_date', label: 'To' },
	{ key: 'total_holidays', label: 'Holidays' },
]
const { rows, page, loading, pageSize, load } = useDocList('Holiday List', [
	'from_date', 'to_date', 'total_holidays',
])

const addOpen = ref(false)
const addFields = [
	{ key: 'holiday_list_name', label: 'Name', required: true },
	{ key: 'from_date', label: 'From Date', type: 'date', required: true },
	{ key: 'to_date', label: 'To Date', type: 'date', required: true },
]
async function addSave(doc) {
	await call('frappe.client.insert', { doc: { doctype: 'Holiday List', ...doc } })
	addOpen.value = false
	load(0)
}
</script>
