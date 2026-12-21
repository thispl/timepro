<template>
	<div class="mb-4 flex flex-wrap items-center justify-between gap-3 border-b-2 border-gold/60 pb-3">
		<h1 class="text-xl font-semibold text-moon">{{ title }}</h1>
		<div class="flex flex-wrap items-center gap-2"><slot /></div>
	</div>
</template>

<script setup>
defineProps({ title: String })
</script>
