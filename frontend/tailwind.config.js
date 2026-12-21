const v = (name) => `rgb(var(--${name}) / <alpha-value>)`
module.exports = {
	presets: [require('frappe-ui/tailwind')],
	content: [
		'./index.html',
		'./src/**/*.{vue,js,ts,jsx,tsx}',
		'./node_modules/frappe-ui/src/components/**/*.{vue,js,ts,jsx,tsx}',
	],
	theme: {
		extend: {
			colors: {
				night: v('night'), night2: v('night2'), night3: v('night3'),
				cobalt: v('cobalt'), swirl: v('swirl'), mist: v('mist'),
				gold: v('gold'), star: v('star'), moon: v('moon'),
				parchment: v('parchment'), inknight: v('inknight'),
				blueslate: v('blueslate'), main: v('main'),
			},
		},
	},
	plugins: [],
}
