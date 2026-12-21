import { ref } from 'vue'
import { call, toast } from 'frappe-ui'

export function useDocList(doctype, fields, { orderBy = 'modified desc', pageSize = 50 } = {}) {
	const rows = ref([])
	const page = ref(0)
	const loading = ref(false)
	const filters = ref({})

	async function load(p = 0, extraFilters = null) {
		page.value = p
		loading.value = true
		try {
			rows.value =
				(await call('frappe.client.get_list', {
					doctype,
					fields: ['name', ...fields],
					filters: extraFilters || filters.value,
					order_by: orderBy,
					limit_start: page.value * pageSize,
					limit_page_length: pageSize,
				})) || []
		} catch {
			rows.value = []
			toast.create({ title: 'Failed to load list', icon: 'alert-circle', iconClasses: 'text-red-600' })
		} finally {
			loading.value = false
		}
	}

	load(0)
	return { rows, page, loading, pageSize, filters, load }
}
