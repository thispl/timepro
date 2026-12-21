<template>
	<div v-if="open" class="fixed inset-0 z-50 flex items-center justify-center bg-night/70 p-4" @click.self="$emit('close')">
		<div class="w-full max-w-md rounded-lg border border-cobalt/50 bg-parchment p-5 text-inknight shadow-xl">
			<h2 class="mb-4 text-lg font-semibold">{{ title }}</h2>
			<div v-for="f in fields" :key="f.key" class="mb-3">
				<label class="mb-1 block text-xs text-blueslate">
					{{ f.label }}<span v-if="f.required" class="text-red-600"> *</span>
				</label>
				<select
					v-if="f.type === 'select' || f.type === 'link'"
					v-model="form[f.key]"
					class="w-full rounded border border-cobalt/40 bg-white px-2 py-1.5 text-sm"
				>
					<option value="">—</option>
					<option v-for="o in optionCache[f.key] || f.options || []" :key="o" :value="o">{{ o }}</option>
				</select>
				<label v-else-if="f.type === 'checkbox'" class="flex items-center gap-2 text-sm">
					<input v-model="form[f.key]" type="checkbox" class="h-4 w-4" />
				</label>
				<input
					v-else
					v-model="form[f.key]"
					:type="f.type || 'text'"
					class="w-full rounded border border-cobalt/40 bg-white px-2 py-1.5 text-sm"
				/>
			</div>
			<div class="mt-4 flex items-center justify-end gap-2">
				<span v-if="error" class="mr-auto text-xs text-red-600">{{ error }}</span>
				<Button @click="$emit('close')">Cancel</Button>
				<Button variant="solid" :loading="saving" @click="save">{{ saveLabel || 'Save' }}</Button>
			</div>
		</div>
	</div>
</template>

<script setup>
import { ref, reactive, watch } from 'vue'
import { call, Button } from 'frappe-ui'

const props = defineProps({
	open: Boolean,
	title: String,
	fields: { type: Array, required: true },
	saveLabel: String,
})
const emit = defineEmits(['close', 'save'])

const form = reactive({})
const optionCache = ref({})
const saving = ref(false)
const error = ref('')

watch(() => props.open, async (o) => {
	if (!o) return
	error.value = ''
	for (const f of props.fields) form[f.key] = f.value ?? ''
	for (const f of props.fields) {
		if (f.type === 'link' && f.doctype && !optionCache.value[f.key]) {
			const r = await call('frappe.client.get_list', {
				doctype: f.doctype,
				fields: ['name'],
				order_by: 'name',
				limit_page_length: 500,
			}).catch(() => [])
			optionCache.value[f.key] = (r || []).map((d) => d.name)
		}
	}
})

async function save() {
	for (const f of props.fields) {
		if (f.required && !form[f.key] && form[f.key] !== 0) {
			error.value = `${f.label} is required`
			return
		}
	}
	saving.value = true
	error.value = ''
	try {
		await emit('save', { ...form })
	} finally {
		saving.value = false
	}
}
</script>
