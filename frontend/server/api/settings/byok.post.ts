import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/settings/byok',{method:'POST',body:await readBody(e)}))
