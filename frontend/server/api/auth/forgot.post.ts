import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/auth/forgot',{method:'POST',body:await readBody(e)}))
