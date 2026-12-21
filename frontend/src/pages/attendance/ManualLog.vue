<template>
	<div>
		<PageHeader title="Manual Log" />
		<div class="mb-6 max-w-md rounded-lg border bg-parchment p-4 text-inknight">
			<div class="mb-3">
				<label class="mb-1 block text-xs text-gray-500">Employee</label>
				<input v-model="empSearch" list="emp-list" placeholder="Search name or ID…" class="w-full rounded border px-2 py-1.5 text-sm" />
				<datalist id="emp-list">
					<option v-for="e in employees" :key="e.name" :value="e.name">{{ e.employee_name }} ({{ e.name }})</option>
				</datalist>
			</div>
			<div class="mb-3">
				<label class="mb-1 block text-xs text-gray-500">Time</label>
				<input v-model="form.time" type="datetime-local" class="w-full rounded border px-2 py-1.5 text-sm" />
			</div>
			<div class="mb-4">
				<label class="mb-1 block text-xs text-gray-500">Type</label>
				<select v-model="form.log_type" class="w-full rounded border px-2 py-1.5 text-sm">
					<option>IN</option>
					<option>OUT</option>
				</select>
			</div>
			<Button variant="solid" :loading="saving" @click="submit">Add Checkin</Button>
			<span v-if="msg" class="ml-3 text-sm" :class="msgOk ? 'text-green-700' : 'text-red-600'">{{ msg }}</span>
		</div>

		<h2 class="mb-2 font-semibold">Recent Checkins</h2>
		<DataTable :columns="cols" :rows="recent.data || []" :loading="recent.loading" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, createResource, Button, toast } from 'frappe-ui'
import PageHeader from '../../components/PageHeader.vue'
import DataTable from '../../components/DataTable.vue'

const cols = [
	{ key: 'employee', label: 'Employee' },
	{ key: 'time', label: 'Time' },
	{ key: 'log_type', label: 'Type' },
	{ key: 'device_id', label: 'Device' },
]
const employees = ref([])
const empSearch = ref('')
const form = ref({ employee: '', time: '', log_type: 'IN' })
const saving = ref(false)
const msg = ref('')
const msgOk = ref(true)

const recent = createResource({
	url: 'frappe.client.get_list',
	params: {
		doctype: 'Employee Checkin',
		fields: ['name', 'employee', 'time', 'log_type', 'device_id'],
		order_by: 'creation desc',
		limit_page_length: 15,
	},
	auto: true,
})

call('frappe.client.get_list', {
	doctype: 'Employee',
	fields: ['name', 'employee_name'],
	filters: { status: 'Active' },
	order_by: 'employee_name',
	limit_page_length: 500,
}).then((r) => {
	employees.value = r || []
	if (employees.value.length) {
		form.value.employee = employees.value[0].name
		empSearch.value = employees.value[0].name
	}
})

async function submit() {
	form.value.employee = empSearch.value.trim()
	const punchTime = form.value.time.replace('T', ' ') + (form.value.time.length === 16 ? ':00' : '')
	if (!form.value.employee || !form.value.time) {
		msg.value = 'Employee and time are required'; msgOk.value = false; return
	}
	if (!employees.value.some((e) => e.name === form.value.employee)) {
		msg.value = 'Pick an employee from the list'; msgOk.value = false; return
	}
	saving.value = true
	try {
		const dup = await call('frappe.client.get_list', {
			doctype: 'Employee Checkin',
			fields: ['name'],
			filters: { employee: form.value.employee, time: punchTime },
			limit_page_length: 1,
		})
		if (dup?.length) {
			msg.value = `A checkin already exists for ${form.value.employee} at ${punchTime}`
			msgOk.value = false
			return
		}
		await call('frappe.client.insert', {
			doc: {
				doctype: 'Employee Checkin',
				employee: form.value.employee,
				time: punchTime,
				log_type: form.value.log_type,
			},
		})
		msg.value = 'Checkin created'; msgOk.value = true
		toast.create({ title: 'Manual checkin added', variant: 'solid' })
		recent.reload()
	} catch (e) {
		msg.value = e?.messages?.[0] || 'Failed to create checkin'; msgOk.value = false
	} finally {
		saving.value = false
	}
}
</script>
