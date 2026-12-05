<template><div class="shell"><header class="topbar"><NuxtLink to="/" class="brand">✦ AI <span>ARCADE</span></NuxtLink><nav class="row"><NuxtLink to="/settings" class="muted">Settings / BYOK</NuxtLink><button class="btn secondary" @click="logout">Sign out</button></nav></header><NuxtPage/><footer class="footer">AI ARCADE · The model writes words. Code decides outcomes.</footer></div></template>
<script setup lang="ts">
const logout=async()=>{try{await $fetch('/api/auth/logout',{method:'POST'})}finally{await navigateTo('/login')}}
</script>
