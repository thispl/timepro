<template>
	<div>
		<div class="mb-4 flex items-center justify-between">
			<h1 class="text-xl font-semibold">Devices</h1>
			<div class="flex items-center gap-3">
				<span v-if="lastRefresh" class="text-xs text-blueslate">
					Updated {{ ago(lastRefresh) }}
				</span>
				<Button variant="solid" @click="addOpen = true">+ Add</Button>
				<Button variant="solid" :loading="devices.loading" @click="refresh">Refresh</Button>
			</div>
		</div>

		<div v-if="devices.error" class="rounded border border-red-200 bg-red-50 p-4 text-sm text-red-700">
			{{ devices.error }}
		</div>
		<p v-else-if="devices.data && !devices.data.length" class="text-sm text-blueslate">
			No devices registered yet. Point a device at this server and it will appear here.
		</p>

		<div v-for="d in devices.data || []" :key="d.name" class="mb-4 rounded-lg border bg-parchment p-4 text-inknight shadow-sm">
			<div class="flex flex-wrap justify-between gap-4">
				<div class="min-w-56">
					<div class="flex items-center gap-2">
						<h2 class="font-semibold">{{ d.device_name || d.name }}</h2>
						<span
							class="rounded-full px-2 py-0.5 text-xs font-semibold"
							:class="isOnline(d) ? 'bg-green-100 text-green-800' : 'bg-red-100 text-red-800'"
						>
							{{ isOnline(d) ? 'Online' : 'Offline' }}
						</span>
					</div>
					<div class="mt-1 text-xs text-blueslate">
						SN {{ d.serial_number }} · {{ d.device_model || '-' }} · FW {{ d.firmware_version || '-' }} · push v{{ d.push_version || '?' }}
					</div>
					<div class="text-xs text-blueslate">
						{{ [d.location, d.company, d.last_known_ip].filter(Boolean).join(' · ') }}
					</div>
				</div>
				<div class="grid flex-1 grid-cols-3 gap-2 sm:grid-cols-6">
					<div v-for="s in statsFor(d)" :key="s.label" class="text-center">
						<div class="text-base font-semibold">{{ s.value }}</div>
						<div class="text-xs text-blueslate">{{ s.label }}</div>
					</div>
				</div>
			</div>
			<div class="mt-1 text-xs text-blueslate">
				Last seen {{ ago(d.last_seen) }} · Last punch {{ ago(d.last_punch) }}
			</div>
			<div class="mt-3 flex flex-wrap gap-2">
				<Button size="sm" @click="runPreset(d, 'sync')">Sync Time</Button>
				<Button size="sm" @click="runPreset(d, 'get_options')">Get Info</Button>
				<Button size="sm" @click="runPreset(d, 'get_users')">Get Users</Button>
				<Button size="sm" @click="runPreset(d, 'check')">Check</Button>
				<Button size="sm" variant="subtle" theme="red" @click="confirmReboot(d)">Reboot</Button>
				<Button size="sm" variant="outline" @click="customFor = customFor === d.name ? null : d.name">
					Custom…
				</Button>
			</div>
			<div v-if="customFor === d.name" class="mt-3 flex gap-2">
				<input
					v-model="customCmd"
					placeholder="iClock command"
					class="w-72 rounded border px-2 py-1 text-sm"
					@keyup.enter="sendCustom(d)"
				/>
				<Button size="sm" variant="solid" @click="sendCustom(d)">Send</Button>
			</div>
		</div>

		<div class="mt-8">
			<div class="mb-2 flex items-center justify-between">
				<h2 class="font-semibold text-moon">Recent Commands</h2>
				<RouterLink to="/device/commands" class="text-sm text-gold hover:underline">View all →</RouterLink>
			</div>
			<div class="overflow-x-auto rounded-lg border border-cobalt/50 bg-parchment text-inknight">
				<table class="w-full text-left text-sm">
					<thead class="border-b border-gold/40 bg-night2 text-xs text-mist">
						<tr>
							<th class="px-3 py-2">ID</th><th class="px-3 py-2">Device</th>
							<th class="px-3 py-2">Command</th><th class="px-3 py-2">Status</th>
							<th class="px-3 py-2">Sent</th><th class="px-3 py-2">Done</th>
						</tr>
					</thead>
					<tbody>
						<tr v-for="r in history.data || []" :key="r.name" class="border-b last:border-0">
							<td class="px-3 py-2 text-xs text-blueslate">{{ r.name }}</td>
							<td class="px-3 py-2">{{ r.device }}</td>
							<td class="max-w-64 truncate px-3 py-2" :title="r.command">{{ r.command }}</td>
							<td class="px-3 py-2">{{ r.status }}{{ r.return_code ? ` (${r.return_code})` : '' }}</td>
							<td class="px-3 py-2 text-xs">{{ fmt(r.sent_at) }}</td>
							<td class="px-3 py-2 text-xs">{{ fmt(r.executed_at) }}</td>
						</tr>
						<tr v-if="history.data && !history.data.length">
							<td colspan="6" class="px-3 py-4 text-center text-sm text-blueslate">No commands yet.</td>
						</tr>
					</tbody>
				</table>
			</div>
		</div>
		<FormModal :open="addOpen" :title="'Add Device'" :fields="addFields" @close="addOpen = false" @save="addSave" />
	</div>
</template>

<script setup>
import { ref } from 'vue'
import { call, createResource, Button, toast } from 'frappe-ui'
import FormModal from '../components/FormModal.vue'
import { ago, fmt } from '../utils'

const customFor = ref(null)
const customCmd = ref('')
const lastRefresh = ref(null)

const devices = createResource({
	url: 'timepro.api.devices_overview',
	auto: true,
})

const history = createResource({
	url: 'timepro.api.command_history',
	params: { limit: 10 },
	auto: true,
})

function isOnline(d) {
	if (!d.last_seen) return false
	return Date.now() - new Date(String(d.last_seen).replace(' ', 'T')).getTime() < 60000
}

function statsFor(d) {
	return [
		{ label: 'Punches today', value: d.today_punches || 0 },
		{ label: 'Total logs', value: d.total_punches || 0 },
		{ label: 'Users', value: d.user_count ?? '-' },
		{ label: 'Device logs', value: d.attlog_count ?? '-' },
		{ label: 'Queued cmds', value: d.queued_commands || 0 },
		{ label: 'Unmapped', value: d.unmapped_punches || 0 },
	]
}

function refresh() {
	devices.reload()
	history.reload()
	lastRefresh.value = new Date()
}

function notify(msg) {
	toast.create({ title: msg, variant: 'subtle' })
}

function runPreset(d, preset) {
	if (preset === 'sync') {
		call('timepro.api.sync_time', { device: d.name }).then(() => notify(`Time sync queued for ${d.name}`))
		return
	}
	const p = preset === 'get_users' ? (d.push_version === '3' ? 'get_users_v3' : 'get_users_v2') : preset
	call('timepro.api.queue_preset', { device: d.name, preset: p }).then(() =>
		notify(`Queued for ${d.name} (device polls every ~2s)`)
	)
}

function confirmReboot(d) {
	if (window.confirm(`Really send REBOOT to ${d.name}?`)) {
		call('timepro.api.queue_preset', { device: d.name, preset: 'reboot' }).then(() => notify('REBOOT queued'))
	}
}

function sendCustom(d) {
	if (!customCmd.value.trim()) return
	call('timepro.api.queue_command', { device: d.name, command: customCmd.value.trim() }).then(() => {
		notify(`Queued "${customCmd.value.slice(0, 40)}"`)
		customCmd.value = ''
		customFor.value = null
	})
}

refresh()
setInterval(refresh, 30000)

const addOpen = ref(false)
// Editable subset of Biometric Device — model/firmware/users/counts/IP are
// filled by the device itself once it connects; registry_code for v3 devices
// and push_version are auto-detected at handshake if left blank.
const addFields = [
	{ key: 'serial_number', label: 'Serial Number', required: true },
	{ key: 'device_name', label: 'Device Name' },
	{ key: 'status', label: 'Status', type: 'select', options: ['Active', 'Offline', 'Disabled'], value: 'Active' },
	{ key: 'company', label: 'Company', type: 'link', doctype: 'Company' },
	{ key: 'location', label: 'Location' },
	{ key: 'push_version', label: 'Push Protocol (blank = auto)', type: 'select', options: ['2', '3'] },
	{ key: 'registry_code', label: 'Registry Code (v3, blank = auto)' },
]
async function addSave(doc) {
	if (!doc.push_version) delete doc.push_version
	if (!doc.registry_code) delete doc.registry_code
	try {
		await call('frappe.client.insert', { doc: { doctype: 'Biometric Device', ...doc } })
	} catch (e) {
		notify(e.messages?.[0] || e.message || 'Could not add device')
		return
	}
	addOpen.value = false
	notify(`Device ${doc.serial_number} added`)
	refresh()
}
</script>
