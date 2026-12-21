<template>
	<div>
		<PageHeader title="Areas">
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
					<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" empty-text="No branches/areas defined." />
		<FormModal :open="addOpen" :title="'Add Area'" :fields="addFields" @close="addOpen = false" @save="addSave" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'
import FormModal from '../../components/FormModal.vue'
import { useDocList } from '../../list'

const cols = [{ key: 'name', label: 'Branch / Area' }]
const { rows, page, loading, pageSize, load } = useDocList('Branch', [])

const addOpen = ref(false)
const addFields = [
	{ key: 'branch', label: 'Area Name', required: true },
]
async function addSave(doc) {
	await call('frappe.client.insert', { doc: { doctype: 'Branch', ...doc } })
	addOpen.value = false
	load(0)
}
</script>
