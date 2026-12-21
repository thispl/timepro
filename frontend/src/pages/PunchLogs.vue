<template>
	<div>
		<div class="mb-4 flex flex-wrap items-center justify-between gap-3">
			<h1 class="text-xl font-semibold">Punch Logs</h1>
			<div class="flex flex-wrap gap-2">
				<select v-model="filters.device" class="rounded border px-2 py-1.5 text-sm" @change="load(0)">
					<option value="">All devices</option>
					<option v-for="d in deviceOptions" :key="d" :value="d">{{ d }}</option>
				</select>
				<select v-model="filters.status" class="rounded border px-2 py-1.5 text-sm" @change="load(0)">
					<option value="">All statuses</option>
					<option>Pending</option>
					<option>Processed</option>
					<option>Unmapped</option>
					<option>Error</option>
				</select>
				<input
					v-model="filters.pin"
					placeholder="PIN"
					class="w-28 rounded border px-2 py-1.5 text-sm"
					@keyup.enter="load(0)"
				/>
				<Button variant="solid" :loading="loading" @click="load(0)">Apply</Button>
			</div>
		</div>

		<div class="overflow-x-auto rounded-lg border border-cobalt/50 bg-parchment text-inknight">
			<table class="w-full text-left text-sm">
				<thead class="border-b border-gold/40 bg-night2 text-xs text-mist">
					<tr>
						<th class="px-3 py-2">PIN</th><th class="px-3 py-2">Device</th>
						<th class="px-3 py-2">Punch Time</th><th class="px-3 py-2">Status</th>
						<th class="px-3 py-2">Employee</th><th class="px-3 py-2">Verify</th>
						<th class="px-3 py-2">Error</th>
					</tr>
				</thead>
				<tbody>
					<tr v-for="r in rows" :key="r.name" class="border-b border-cobalt/20 last:border-0">
						<td class="px-3 py-2 font-medium">{{ r.pin }}</td>
						<td class="px-3 py-2">{{ r.device }}</td>
						<td class="px-3 py-2">{{ r.punch_time }}</td>
						<td class="px-3 py-2">
							<span
								class="rounded-full px-2 py-0.5 text-xs font-semibold"
								:class="statusClass(r.processing_status)"
							>
								{{ r.processing_status }}
							</span>
						</td>
						<td class="px-3 py-2">{{ r.employee || '-' }}</td>
						<td class="px-3 py-2 text-xs">{{ r.verify_mode }}</td>
						<td class="max-w-48 truncate px-3 py-2 text-xs text-red-600" :title="r.error_message">
							{{ r.error_message }}
						</td>
					</tr>
					<tr v-if="!loading && !rows.length">
						<td colspan="7" class="px-3 py-4 text-center text-sm text-blueslate">No punch logs found.</td>
					</tr>
				</tbody>
			</table>
		</div>

		<div class="mt-3 flex items-center justify-between text-sm">
			<span class="text-blueslate">{{ rows.length }} rows · page {{ page + 1 }}</span>
			<div class="flex gap-2">
				<Button size="sm" :disabled="page === 0" @click="load(page - 1)">← Prev</Button>
				<Button size="sm" :disabled="rows.length < pageSize" @click="load(page + 1)">Next →</Button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, createResource, Button } from 'frappe-ui'

const pageSize = 50
const page = ref(0)
const rows = ref([])
const loading = ref(false)
const filters = ref({ device: '', status: '', pin: '' })

const deviceOptions = ref([])
const devicesRes = createResource({ url: 'timepro.api.devices_overview', auto: true })
devicesRes.onSuccess((d) => (deviceOptions.value = (d || []).map((x) => x.name)))

function statusClass(s) {
	return {
		Processed: 'bg-green-100 text-green-800',
		Pending: 'bg-yellow-100 text-yellow-800',
		Unmapped: 'bg-orange-100 text-orange-800',
		Error: 'bg-red-100 text-red-800',
	}[s] || 'bg-gray-100 text-gray-800'
}

function buildFilters() {
	const f = []
	if (filters.value.device) f.push(['device', '=', filters.value.device])
	if (filters.value.status) f.push(['processing_status', '=', filters.value.status])
	if (filters.value.pin) f.push(['pin', 'like', `%${filters.value.pin}%`])
	return f
}

async function load(p) {
	page.value = p
	loading.value = true
	const res = await call('frappe.client.get_list', {
		doctype: 'ADMS Punch Log',
		fields: ['name', 'pin', 'device', 'punch_time', 'processing_status', 'employee', 'verify_mode', 'error_message'],
		filters: buildFilters(),
		order_by: 'punch_time desc',
		limit_start: page.value * pageSize,
		limit_page_length: pageSize,
	})
	rows.value = res || []
	loading.value = false
}

load(0)
</script>
