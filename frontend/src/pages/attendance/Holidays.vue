<template>
	<div>
		<PageHeader title="Holidays">
			<select v-model="list" class="rounded border px-2 py-1.5 text-sm" @change="loadList">
				<option v-for="h in holidayLists" :key="h.name" :value="h.name">{{ h.name }}</option>
			</select>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" empty-text="No holidays in this list." />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'

const cols = [
	{ key: 'holiday_date', label: 'Date' },
	{ key: 'description', label: 'Description' },
]
const holidayLists = ref([])
const list = ref('')
const rows = ref([])
const loading = ref(false)

call('frappe.client.get_list', {
	doctype: 'Holiday List',
	fields: ['name', 'total_holidays'],
	order_by: 'creation desc',
}).then(async (r) => {
	holidayLists.value = r || []
	if (holidayLists.value.length) {
		list.value = holidayLists.value[0].name
		loadList()
	}
})

async function loadList() {
	if (!list.value) return
	loading.value = true
	try {
		const doc = await call('frappe.client.get', { doctype: 'Holiday List', name: list.value })
		rows.value = (doc?.holidays || []).slice().sort((a, b) => a.holiday_date.localeCompare(b.holiday_date))
	} finally {
		loading.value = false
	}
}
</script>
