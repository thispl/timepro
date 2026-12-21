<template>
	<div>
		<div class="mb-4 flex items-center justify-between">
			<h1 class="text-xl font-semibold">Command History</h1>
			<Button variant="solid" :loading="res.loading" @click="res.reload()">Refresh</Button>
		</div>
		<div class="overflow-x-auto rounded-lg border border-cobalt/50 bg-parchment text-inknight">
			<table class="w-full text-left text-sm">
				<thead class="border-b border-gold/40 bg-night2 text-xs text-mist">
					<tr>
						<th class="px-3 py-2">ID</th><th class="px-3 py-2">Device</th>
						<th class="px-3 py-2">Command</th><th class="px-3 py-2">Status</th>
						<th class="px-3 py-2">Ret</th><th class="px-3 py-2">Sent</th>
						<th class="px-3 py-2">Done</th><th class="px-3 py-2">Response</th>
					</tr>
				</thead>
				<tbody>
					<tr v-for="r in res.data || []" :key="r.name" class="border-b border-cobalt/20 last:border-0">
						<td class="px-3 py-2 text-xs text-blueslate">{{ r.name }}</td>
						<td class="px-3 py-2">{{ r.device }}</td>
						<td class="max-w-64 truncate px-3 py-2" :title="r.command">{{ r.command }}</td>
						<td class="px-3 py-2">
							<span
								class="rounded-full px-2 py-0.5 text-xs font-semibold"
								:class="statusClass(r.status)"
							>
								{{ r.status }}
							</span>
						</td>
						<td class="px-3 py-2">{{ r.return_code ?? '-' }}</td>
						<td class="px-3 py-2 text-xs">{{ r.sent_at || '-' }}</td>
						<td class="px-3 py-2 text-xs">{{ r.executed_at || '-' }}</td>
						<td class="max-w-56 truncate px-3 py-2 text-xs" :title="r.response">{{ r.response }}</td>
					</tr>
					<tr v-if="res.data && !res.data.length">
						<td colspan="8" class="px-3 py-4 text-center text-sm text-blueslate">No commands yet.</td>
					</tr>
				</tbody>
			</table>
		</div>
	</div>
</template>

<script setup>
import { createResource, Button } from 'frappe-ui'

const res = createResource({
	url: 'timepro.api.command_history',
	params: { limit: 100 },
	auto: true,
})

function statusClass(s) {
	return {
		Queued: 'bg-blue-100 text-blue-800',
		Sent: 'bg-yellow-100 text-yellow-800',
		Executed: 'bg-green-100 text-green-800',
		Failed: 'bg-red-100 text-red-800',
	}[s] || 'bg-gray-100 text-gray-800'
}
</script>
