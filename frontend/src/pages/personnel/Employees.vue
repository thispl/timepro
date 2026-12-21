<template>
	<div>
		<PageHeader title="Employees">
			<input v-model="search" placeholder="Search name / PIN" class="w-56 rounded border px-2 py-1.5 text-sm" @keyup.enter="doSearch" />
			<Button variant="solid" :loading="loading" @click="doSearch">Search</Button>
					<Button variant="solid" @click="addOpen = true">+ Add</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
		<FormModal :open="addOpen" :title="'Add Employee'" :fields="addFields" @close="addOpen = false" @save="addSave" />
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
	{ key: 'name', label: 'ID' },
	{ key: 'employee_name', label: 'Name' },
	{ key: 'department', label: 'Department' },
	{ key: 'designation', label: 'Position' },
	{ key: 'attendance_device_id', label: 'Device PIN' },
	{ key: 'status', label: 'Status' },
	{ key: 'date_of_joining', label: 'Joined' },
]
const search = ref('')
const { rows, page, loading, pageSize, filters, load } = useDocList('Employee', [
	'employee_name', 'department', 'designation', 'attendance_device_id', 'status', 'date_of_joining',
])
function doSearch() {
	filters.value = search.value
		? { employee_name: ['like', `%${search.value}%`] }
		: {}
	load(0)
}

const addOpen = ref(false)
const addFields = [
	{ key: 'first_name', label: 'First Name', required: true },
	{ key: 'last_name', label: 'Last Name' },
	{ key: 'gender', label: 'Gender', type: 'select', options: ['Male', 'Female', 'Other'], required: true },
	{ key: 'date_of_birth', label: 'Date of Birth', type: 'date', required: true },
	{ key: 'date_of_joining', label: 'Date of Joining', type: 'date', required: true, value: new Date().toISOString().slice(0, 10) },
	{ key: 'company', label: 'Company', type: 'link', doctype: 'Company', required: true },
	{ key: 'department', label: 'Department', type: 'link', doctype: 'Department' },
	{ key: 'designation', label: 'Position', type: 'link', doctype: 'Designation' },
	{ key: 'attendance_device_id', label: 'Device PIN' },
]
async function addSave(doc) {
	await call('frappe.client.insert', { doc: { doctype: 'Employee', ...doc } })
	addOpen.value = false
	load(0)
}
</script>
