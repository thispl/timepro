<template>
	<div class="flex min-h-screen bg-night text-main">
		<aside class="flex w-56 flex-shrink-0 flex-col bg-night2 text-mist">
			<div class="border-b border-cobalt px-4 py-4">
				<div class="flex items-center gap-2">
					<img :src="markUrl" class="h-9 w-9" alt="TimePro" />
					<div class="text-lg font-bold tracking-widest text-star">TimePro</div>
				</div>
				<div class="mt-0.5 text-xs text-swirl">Attendance Management</div>
			</div>
			<nav class="flex-1 overflow-y-auto py-2 text-sm">
				<RouterLink to="/" class="block px-4 py-2 hover:bg-night2" active-class="bg-night2 text-star" exact-active-class="bg-night2 text-star">
					Dashboard
				</RouterLink>
				<div v-for="section in menu" :key="section.title">
					<button
						class="flex w-full items-center justify-between px-4 py-2 text-left font-semibold text-mist hover:bg-night2"
						@click="toggle(section.title)"
					>
						{{ section.title }}
						<span class="text-xs text-gold">{{ open[section.title] ? '▾' : '▸' }}</span>
					</button>
					<div v-show="open[section.title]">
						<RouterLink
							v-for="item in section.items"
							:key="item.to"
							:to="item.to"
							class="block border-l-2 border-transparent py-1.5 pl-8 pr-4 text-swirl hover:bg-night2 hover:text-moon"
							active-class="border-gold bg-night2 text-star"
						>
							{{ item.label }}
						</RouterLink>
					</div>
				</div>
			</nav>
			<div class="border-t border-cobalt px-4 py-3 text-xs text-swirl">
				<a href="/desk" class="hover:text-gold">Desk →</a>
			</div>
		</aside>
		<main class="flex-1 overflow-y-auto px-6 py-6">
			<RouterView />
		</main>
		<button
			class="fixed bottom-4 right-4 z-50 rounded-full border border-gold/70 bg-night2 px-3 py-2 text-xs font-semibold text-moon shadow-lg hover:bg-night3"
			:title="'Sky theme — ' + hint"
			@click="cycleTheme"
		>{{ themeLabel }}</button>
	</div>
</template>

<script setup>
import { reactive, ref, computed, watch, onMounted, onUnmounted } from 'vue'

const markUrl = '/assets/timepro/images/timepro-mark.svg'

// Time-dynamic sky: auto by system hour, toggle overrides for testing
const ORDER = ['auto', 'dawn', 'day', 'dusk', 'night']
const ICONS = { auto: '✦', dawn: '◐', day: '☀', dusk: '◑', night: '☾' }
const hint = 'dawn 5-8 · day 8-17 · dusk 17-19 · night 19-5'
const pref = ref(localStorage.getItem('tp-theme') || 'auto')
const hour = ref(new Date().getHours())

const autoTheme = computed(() => {
	const h = hour.value
	return h >= 5 && h < 8 ? 'dawn' : h >= 8 && h < 17 ? 'day' : h >= 17 && h < 19 ? 'dusk' : 'night'
})
const theme = computed(() => (pref.value === 'auto' ? autoTheme.value : pref.value))
const themeLabel = computed(() =>
	`${ICONS[pref.value]} ${pref.value === 'auto' ? `Auto · ${autoTheme.value}` : pref.value}`
)
watch(theme, (t) => {
	const el = document.documentElement
	if (el.dataset.theme && el.dataset.theme !== t) {
		el.classList.add('theme-morph')
		setTimeout(() => el.classList.remove('theme-morph'), 1100)
	}
	el.dataset.theme = t
}, { immediate: true })

let timer
onMounted(() => { timer = setInterval(() => { hour.value = new Date().getHours() }, 60000) })
onUnmounted(() => clearInterval(timer))

function cycleTheme() {
	pref.value = ORDER[(ORDER.indexOf(pref.value) + 1) % ORDER.length]
	localStorage.setItem('tp-theme', pref.value)
}

const menu = [
	{
		title: 'Personnel',
		items: [
			{ to: '/personnel/employees', label: 'Employees' },
			{ to: '/personnel/departments', label: 'Departments' },
			{ to: '/personnel/positions', label: 'Positions' },
			{ to: '/personnel/areas', label: 'Areas' },
			{ to: '/personnel/holiday-lists', label: 'Holiday Locations' },
		],
	},
	{
		title: 'Device',
		items: [
			{ to: '/device/devices', label: 'Devices' },
			{ to: '/device/commands', label: 'Device Commands' },
			{ to: '/device/transactions', label: 'Transactions' },
			{ to: '/device/unregistered', label: 'Unregistered Txns' },
			{ to: '/device/users', label: 'Device Users' },
			{ to: '/device/logs', label: 'Logs' },
		],
	},
	{
		title: 'Attendance',
		items: [
			{ to: '/attendance/checkins', label: 'Transactions' },
			{ to: '/attendance/manual-log', label: 'Manual Log' },
			{ to: '/attendance/attendance', label: 'Attendance' },
			{ to: '/attendance/shifts', label: 'Shifts' },
			{ to: '/attendance/assignments', label: 'Schedules' },
			{ to: '/attendance/leaves', label: 'Leave Applications' },
			{ to: '/attendance/leave-types', label: 'Leave Types' },
			{ to: '/attendance/holidays', label: 'Holidays' },
		],
	},
	{
		title: 'Reports',
		items: [
			{ to: '/reports/daily', label: 'Daily Attendance' },
			{ to: '/reports/first-last', label: 'First-In Last-Out' },
			{ to: '/reports/late-early', label: 'Late & Early' },
			{ to: '/reports/absent', label: 'Absent' },
			{ to: '/reports/monthly', label: 'Monthly Summary' },
		],
	},
	{
		title: 'System',
		items: [
			{ to: '/system/users', label: 'Users' },
			{ to: '/system/settings', label: 'Settings' },
			{ to: '/system/about', label: 'About' },
		],
	},
]

const open = reactive(Object.fromEntries(menu.map((s) => [s.title, true])))
function toggle(t) {
	open[t] = !open[t]
}
</script>
