<template>
	<div>
		<PageHeader title="Positions">
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
					<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
		<FormModal :open="addOpen" :title="'Add Position'" :fields="addFields" @close="addOpen = false" @save="addSave" />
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
	{ key: 'name', label: 'Position' },
	{ key: 'description', label: 'Description' },
]
const { rows, page, loading, pageSize, load } = useDocList('Designation', ['description'])

const addOpen = ref(false)
const addFields = [
	{ key: 'designation_name', label: 'Position Name', required: true },
	{ key: 'description', label: 'Description' },
]
async function addSave(doc) {
	await call('frappe.client.insert', { doc: { doctype: 'Designation', ...doc } })
	addOpen.value = false
	load(0)
}
</script>
