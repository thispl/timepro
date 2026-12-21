"""PWA support — serves /timepro/manifest.json and /timepro/sw.js so the
service worker's max scope (/timepro/) covers the SPA and nothing else."""

import frappe
from frappe.website.page_renderers.base_renderer import BaseRenderer

MANIFEST = {
	"name": "TimePro — Attendance Management",
	"short_name": "TimePro",
	"start_url": "/timepro/",
	"scope": "/timepro/",
	"display": "standalone",
	"background_color": "#0a1428",
	"theme_color": "#0a1428",
	"icons": [
		{
			"src": "/assets/timepro/images/icon-192.png",
			"sizes": "192x192",
			"type": "image/png",
			"purpose": "any",
		},
		{
			"src": "/assets/timepro/images/icon-512.png",
			"sizes": "512x512",
			"type": "image/png",
			"purpose": "any maskable",
		},
	],
}

SW_JS = """
const CACHE = 'timepro-pwa-v1';
const SHELL = [
	'/timepro/',
	'/timepro/manifest.json',
	'/assets/timepro/images/icon-192.png',
	'/assets/timepro/images/timepro-mark.png',
];

self.addEventListener('install', (e) => {
	e.waitUntil(
		caches.open(CACHE)
			.then((c) => Promise.allSettled(SHELL.map((u) => c.add(u))))
			.then(() => self.skipWaiting())
	);
});

self.addEventListener('activate', (e) => {
	e.waitUntil(
		caches.keys()
			.then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
			.then(() => self.clients.claim())
	);
});

self.addEventListener('fetch', (e) => {
	if (e.request.method !== 'GET' || new URL(e.request.url).origin !== location.origin) return;
	e.respondWith(
		fetch(e.request)
			.then((r) => {
				if (r.ok && (e.request.url.includes('/assets/') || e.request.mode === 'navigate')) {
					const cp = r.clone();
					caches.open(CACHE).then((c) => c.put(e.request, cp));
				}
				return r;
			})
			.catch(() =>
				caches.match(e.request).then(
					(r) => r || (e.request.mode === 'navigate' ? caches.match('/timepro/') : undefined)
				)
			)
	);
});
"""


class PWARenderer(BaseRenderer):
	"""Serves PWA files under /timepro/ so the whole site isn't affected.

	Renders on the pre-route-rule path (frappe.local.path) since
	/timepro/<path> URLs are rewritten to the "timepro" endpoint before
	renderers run.
	"""

	def can_render(self):
		return getattr(frappe.local, "path", "") in ("timepro/sw.js", "timepro/manifest.json")

	def render(self):
		if frappe.local.path == "timepro/sw.js":
			return self.build_response(SW_JS, headers={"Content-Type": "text/javascript"})
		return self.build_response(MANIFEST)
