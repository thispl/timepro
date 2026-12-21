/* TimePro sky theme — dawn/day/dusk/night by system hour + test toggle */
(function () {
	var ORDER = ['auto', 'dawn', 'day', 'dusk', 'night'];
	function autoTheme() {
		var h = new Date().getHours();
		return h >= 5 && h < 8 ? 'dawn' : h >= 8 && h < 17 ? 'day' : h >= 17 && h < 19 ? 'dusk' : 'night';
	}
	function pref() { return localStorage.getItem('tp-theme') || 'auto'; }
	function apply() {
		var el = document.documentElement;
		var t = pref() === 'auto' ? autoTheme() : pref();
		if (el.dataset.theme && el.dataset.theme !== t) {
			el.classList.add('theme-morph');
			setTimeout(function () { el.classList.remove('theme-morph'); }, 1100);
		}
		el.dataset.theme = t;
	}
	apply();
	setInterval(apply, 60000);
	document.addEventListener('DOMContentLoaded', function () {
		var b = document.createElement('button');
		b.title = 'Sky theme — dawn 5-8 · day 8-17 · dusk 17-19 · night 19-5';
		b.style.cssText = 'position:fixed;bottom:16px;right:16px;z-index:9999;padding:6px 12px;border-radius:999px;font-size:12px;font-weight:600;box-shadow:0 2px 8px rgba(0,0,0,.3);cursor:pointer';
		function refresh() {
			var c = getComputedStyle(document.documentElement);
			var t = pref();
			b.textContent = (t === 'auto' ? 'Auto · ' : '') + (t === 'auto' ? autoTheme() : t);
			b.style.background = 'rgb(' + c.getPropertyValue('--night2') + ')';
			b.style.color = 'rgb(' + c.getPropertyValue('--moon') + ')';
			b.style.border = '1px solid rgb(' + c.getPropertyValue('--gold') + ')';
		}
		b.onclick = function () {
			var i = ORDER.indexOf(pref());
			localStorage.setItem('tp-theme', ORDER[(i + 1) % ORDER.length]);
			apply(); refresh();
		};
		refresh();
		new MutationObserver(refresh).observe(document.documentElement, { attributes: true, attributeFilter: ['data-theme'] });
		document.body.appendChild(b);
	});
})();
