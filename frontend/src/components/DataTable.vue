<template>
	<div class="overflow-x-auto rounded-lg border border-cobalt/50 bg-parchment text-inknight shadow-lg shadow-night2/40">
		<table class="w-full text-left text-sm">
			<thead class="border-b border-gold/40 bg-night2 text-xs uppercase tracking-wide text-mist">
				<tr>
					<th v-for="c in columns" :key="c.key" class="px-3 py-2">{{ c.label }}</th>
				</tr>
			</thead>
			<tbody>
				<tr v-for="(row, i) in rows" :key="row.name || i" class="border-b border-cobalt/20 last:border-0 hover:bg-gold/10">
					<td v-for="c in columns" :key="c.key" class="px-3 py-2" :class="c.cls">
						<slot :name="c.key" :row="row">{{ row[c.key] ?? '-' }}</slot>
					</td>
				</tr>
				<tr v-if="!loading && !rows.length">
					<td :colspan="columns.length" class="px-3 py-6 text-center text-sm text-blueslate">
						{{ emptyText || 'No records found.' }}
					</td>
				</tr>
				<tr v-if="loading">
					<td :colspan="columns.length" class="px-3 py-6 text-center text-sm text-swirl">Loading…</td>
				</tr>
			</tbody>
		</table>
	</div>
	<div v-if="paged" class="mt-3 flex items-center justify-between text-sm">
		<span class="text-swirl">{{ rows.length }} rows · page {{ page + 1 }}</span>
		<div class="flex gap-2">
			<Button size="sm" :disabled="page === 0" @click="$emit('page', page - 1)">← Prev</Button>
			<Button size="sm" :disabled="rows.length < pageSize" @click="$emit('page', page + 1)">Next →</Button>
		</div>
	</div>
</template>

<script setup>
import { Button } from 'frappe-ui'

defineProps({
	columns: { type: Array, required: true },
	rows: { type: Array, default: () => [] },
	loading: Boolean,
	emptyText: String,
	paged: Boolean,
	page: { type: Number, default: 0 },
	pageSize: { type: Number, default: 50 },
})
defineEmits(['page'])
</script>
