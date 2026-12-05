import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/auth/username',{method:'PUT',body:await readBody(e)}))
