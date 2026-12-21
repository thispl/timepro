<template>
	<div>
		<PageHeader title="Device Logs">
			<div class="flex rounded border text-sm">
				<button
					v-for="t in tabs" :key="t.key"
					class="px-3 py-1.5"
					:class="tab === t.key ? 'bg-night2 text-star' : 'bg-parchment text-inknight'"
					@click="tab = t.key; load(0)"
				>{{ t.label }}</button>
			</div>
			<Button variant="solid" :loading="loading" @click="load(0)">Refresh</Button>
		</PageHeader>
		<DataTable :columns="cols" :rows="rows" :loading="loading" paged :page="page" :page-size="pageSize" @page="load" />
	</div>
</template>

<script setup>
import { ref, computed } from 'vue'
import { call, Button } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'

const tabs = [
	{ key: 'operation', label: 'Operation Log' },
	{ key: 'error', label: 'Error Log' },
]
const tab = ref('operation')
const rows = ref([])
const page = ref(0)
const loading = ref(false)
const pageSize = 50

const cols = computed(() =>
	tab.value === 'operation'
		? [
			{ key: 'name', label: 'ID' },
			{ key: 'device', label: 'Device' },
			{ key: 'response', label: 'Event' },
			{ key: 'executed_at', label: 'Time' },
		]
		: [
			{ key: 'name', label: 'ID' },
			{ key: 'method', label: 'Where' },
			{ key: 'error', label: 'Error' },
			{ key: 'creation', label: 'Time' },
		]
)

async function load(p) {
	page.value = p
	loading.value = true
	try {
		if (tab.value === 'operation') {
			rows.value = await call('frappe.client.get_list', {
				doctype: 'Device Command',
				fields: ['name', 'device', 'response', 'executed_at'],
				filters: { command: 'OPERLOG' },
				order_by: 'modified desc',
				limit_start: page.value * pageSize,
				limit_page_length: pageSize,
			}) || []
		} else {
			rows.value = await call('frappe.client.get_list', {
				doctype: 'Error Log',
				fields: ['name', 'method', 'error', 'creation'],
				order_by: 'creation desc',
				limit_start: page.value * pageSize,
				limit_page_length: pageSize,
			}) || []
		}
	} finally {
		loading.value = false
	}
}
load(0)
</script>
