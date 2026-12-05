import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>{try{return await gateway(e,'/auth/logout',{method:'POST'})}finally{deleteCookie(e,'arcade_access',{path:'/'});deleteCookie(e,'arcade_refresh',{path:'/'})}})
