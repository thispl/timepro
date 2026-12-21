<template>
	<div>
		<PageHeader title="Dashboard">
			<Button variant="solid" icon-left="refresh-cw" :loading="stats.loading" @click="stats.reload(); charts.reload()">Refresh</Button>
		</PageHeader>
		<div v-if="stats.data" class="grid grid-cols-2 gap-4 sm:grid-cols-3 lg:grid-cols-4">
			<div v-for="c in cards" :key="c.label" class="rounded-lg border border-cobalt/50 bg-parchment p-4 text-inknight shadow-sm">
				<div class="text-2xl font-bold text-inknight" :class="c.color">{{ c.value }}</div>
				<div class="mt-1 text-xs text-blueslate">{{ c.label }}</div>
				<RouterLink v-if="c.to" :to="c.to" class="text-xs text-gold hover:underline">View →</RouterLink>
			</div>
		</div>

		<div class="mt-6 grid grid-cols-1 gap-4 lg:grid-cols-2">
			<div class="rounded-lg border border-cobalt/50 bg-parchment p-4 text-inknight shadow-sm">
				<h2 class="mb-2 font-semibold">Present — Last 14 Days</h2>
				<div class="h-80">
					<AxisChart v-if="charts.data" :config="trendConfig" />
				</div>
			</div>
			<div class="rounded-lg border border-cobalt/50 bg-parchment p-4 text-inknight shadow-sm">
				<h2 class="mb-2 font-semibold">Headcount by Department</h2>
				<div v-if="charts.data && charts.data.departments.length" class="h-80">
					<DonutChart :config="deptConfig" />
				</div>
				<p v-else class="py-8 text-center text-sm text-blueslate">No employees yet.</p>
			</div>
		</div>
	</div>
</template>

<script setup>
import { computed } from 'vue'
import { createResource, Button, AxisChart, DonutChart } from 'frappe-ui'
import PageHeader from '../components/PageHeader.vue'

const stats = createResource({ url: 'timepro.api.dashboard_stats', auto: true })
const charts = createResource({ url: 'timepro.api.dashboard_charts', auto: true })

const cards = computed(() => {
	const d = stats.data || {}
	return [
		{ label: 'Devices Online', value: `${d.devices_online ?? '-'} / ${d.devices_total ?? '-'}`, color: 'text-green-700', to: '/device/devices' },
		{ label: 'Punches Today', value: d.punches_today ?? '-', to: '/device/transactions' },
		{ label: 'Unmapped Punches', value: d.unmapped_punches ?? '-', color: 'text-orange-600', to: '/device/unregistered' },
		{ label: 'Queued Commands', value: d.queued_commands ?? '-', to: '/device/commands' },
		{ label: 'Active Employees', value: d.employees ?? '-', to: '/personnel/employees' },
		{ label: 'Present Today', value: d.present_today ?? '-', color: 'text-green-700', to: '/reports/daily' },
		{ label: 'Absent Today', value: d.absent_today ?? '-', color: 'text-red-600', to: '/reports/absent' },
		{ label: 'Pending Leaves', value: d.pending_leaves ?? '-', color: 'text-yellow-700', to: '/attendance/leaves' },
	]
})

const trendConfig = computed(() => ({
	title: '',
	data: charts.data?.trend || [],
	xAxis: { key: 'day', type: 'time', timeGrain: 'day', title: 'Day' },
	yAxis: { title: 'Present', yMin: 0 },
	series: [{ name: 'present', type: 'bar' }],
}))

const deptConfig = computed(() => ({
	title: '',
	data: charts.data?.departments || [],
	categoryColumn: 'department',
	valueColumn: 'headcount',
}))
</script>
