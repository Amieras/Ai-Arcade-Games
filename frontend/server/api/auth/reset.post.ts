import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/auth/reset',{method:'POST',body:await readBody(e)}))
