import { defineConfig } from 'vite'
import vue from '@vitejs/plugin-vue'
import Icons from 'unplugin-icons/vite'
import path from 'path'

export default defineConfig(({ mode }) => ({
	base: mode === 'development' ? '/' : '/assets/timepro/frontend/',
	plugins: [vue(), Icons({ autoInstall: true })],
	server: {
		port: 8081,
		hmr: { protocol: 'ws', host: 'localhost', port: 8081 },
		proxy: {
			'^/(api|app|assets|files)': {
				target: 'http://127.0.0.1:8001',
				changeOrigin: true,
				headers: {
					'Host': 'timepro.localhost',
					'X-Frappe-Site-Name': 'timepro.localhost',
				},
				secure: false,
			},
		},
	},
	resolve: {
		alias: { '@': path.resolve(__dirname, 'src') },
	},
	build: {
		outDir: '../timepro/public/frontend',
		emptyOutDir: true,
		target: 'es2015',
		rollupOptions: {
			input: path.resolve(__dirname, 'index.html'),
		},
	},
}))
