<template>
	<div>
		<PageHeader title="Departments">
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
					<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
		<FormModal :open="addOpen" :title="'Add Department'" :fields="addFields" @close="addOpen = false" @save="addSave" />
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
	{ key: 'name', label: 'Department' },
	{ key: 'parent_department', label: 'Parent' },
	{ key: 'company', label: 'Company' },
	{ key: 'disabled', label: 'Disabled' },
]
const { rows, page, loading, pageSize, load } = useDocList('Department', [
	'parent_department', 'company', 'disabled',
])

const addOpen = ref(false)
const addFields = [
	{ key: 'department_name', label: 'Department Name', required: true },
	{ key: 'company', label: 'Company', type: 'link', doctype: 'Company', required: true },
	{ key: 'parent_department', label: 'Parent Department', type: 'link', doctype: 'Department' },
	{ key: 'is_group', label: 'Is Group', type: 'checkbox' },
]
async function addSave(doc) {
	doc.is_group = doc.is_group ? 1 : 0
	await call('frappe.client.insert', { doc: { doctype: 'Department', ...doc } })
	addOpen.value = false
	load(0)
}
</script>
