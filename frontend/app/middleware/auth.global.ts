export default defineNuxtRouteMiddleware(async to=>{
 if(['/login','/forgot','/reset'].includes(to.path)) return
 try {
  if(import.meta.server){const headers=useRequestHeaders(['cookie']);await $fetch('/api/me',{headers})}
  else await $fetch('/api/me')
 } catch { return navigateTo('/login') }
})
