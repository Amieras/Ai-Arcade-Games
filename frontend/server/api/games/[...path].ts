import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>{const path=getRouterParam(e,'path')||'';const method=e.method;const body=['POST','PUT','PATCH'].includes(method)?await readBody(e):undefined;return gateway(e,'/games/'+path,{method,body})})
