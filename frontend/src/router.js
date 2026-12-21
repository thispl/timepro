import { createRouter, createWebHistory } from 'vue-router'

const routes = [
	{ path: '/', component: () => import('./pages/Home.vue') },

	{ path: '/personnel/employees', component: () => import('./pages/personnel/Employees.vue') },
	{ path: '/personnel/departments', component: () => import('./pages/personnel/Departments.vue') },
	{ path: '/personnel/positions', component: () => import('./pages/personnel/Positions.vue') },
	{ path: '/personnel/areas', component: () => import('./pages/personnel/Areas.vue') },
	{ path: '/personnel/holiday-lists', component: () => import('./pages/personnel/HolidayLists.vue') },

	{ path: '/device/devices', component: () => import('./pages/Dashboard.vue') },
	{ path: '/device/commands', component: () => import('./pages/CommandHistory.vue') },
	{ path: '/device/transactions', component: () => import('./pages/PunchLogs.vue') },
	{ path: '/device/unregistered', component: () => import('./pages/device/Unregistered.vue') },
	{ path: '/device/users', component: () => import('./pages/DeviceUsers.vue') },
	{ path: '/device/logs', component: () => import('./pages/device/Logs.vue') },

	{ path: '/attendance/checkins', component: () => import('./pages/attendance/Checkins.vue') },
	{ path: '/attendance/manual-log', component: () => import('./pages/attendance/ManualLog.vue') },
	{ path: '/attendance/attendance', component: () => import('./pages/attendance/Attendance.vue') },
	{ path: '/attendance/shifts', component: () => import('./pages/attendance/Shifts.vue') },
	{ path: '/attendance/assignments', component: () => import('./pages/attendance/ShiftAssignments.vue') },
	{ path: '/attendance/leaves', component: () => import('./pages/attendance/Leaves.vue') },
	{ path: '/attendance/leave-types', component: () => import('./pages/attendance/LeaveTypes.vue') },
	{ path: '/attendance/holidays', component: () => import('./pages/attendance/Holidays.vue') },

	{ path: '/reports/daily', component: () => import('./pages/reports/DailyAttendance.vue') },
	{ path: '/reports/first-last', component: () => import('./pages/reports/FirstLast.vue') },
	{ path: '/reports/late-early', component: () => import('./pages/reports/LateEarly.vue') },
	{ path: '/reports/absent', component: () => import('./pages/reports/Absent.vue') },
	{ path: '/reports/monthly', component: () => import('./pages/reports/MonthlySummary.vue') },

	{ path: '/system/users', component: () => import('./pages/system/Users.vue') },
	{ path: '/system/settings', component: () => import('./pages/system/Settings.vue') },
	{ path: '/system/about', component: () => import('./pages/system/About.vue') },
]

const router = createRouter({
	history: createWebHistory('/timepro'),
	routes,
})

export default router
