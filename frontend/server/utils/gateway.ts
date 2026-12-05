import type { H3Event } from 'h3'
function mergeCookies(original:string, setCookies:string[]){
 const jar=new Map<string,string>()
 for(const part of original.split(';')){const i=part.indexOf('=');if(i>0)jar.set(part.slice(0,i).trim(),part.slice(i+1).trim())}
 for(const cookie of setCookies){const pair=cookie.split(';',1)[0];const i=pair.indexOf('=');if(i>0)jar.set(pair.slice(0,i).trim(),pair.slice(i+1).trim())}
 return [...jar.entries()].map(([k,v])=>`${k}=${v}`).join('; ')
}
export async function gateway(event:H3Event,path:string,options:any={}){
 const config=useRuntimeConfig(event); let cookie=event.node.req.headers.cookie||''
 const call=()=> $fetch.raw(path,{baseURL:config.gatewayUrl,...options,headers:{...(options.headers||{}),cookie}})
 try{return (await call())._data}
 catch(error:any){
  if(error?.response?.status!==401) throw error
  const refreshed=await $fetch.raw('/auth/refresh',{baseURL:config.gatewayUrl,method:'POST',headers:{cookie}})
  const setCookies=refreshed.headers.getSetCookie()
  for(const value of setCookies) appendResponseHeader(event,'set-cookie',value)
  cookie=mergeCookies(cookie,setCookies)
  return (await call())._data
 }
}
