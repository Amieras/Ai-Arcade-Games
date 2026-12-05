export default defineEventHandler(event=>{
  if(event.path.startsWith('/api/')){
    setResponseHeader(event,'Cache-Control','no-store')
    setResponseHeader(event,'X-Content-Type-Options','nosniff')
    setResponseHeader(event,'Referrer-Policy','no-referrer')
  }
})
