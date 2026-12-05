import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/auth/change-password',{method:'PUT',body:await readBody(e)}))
