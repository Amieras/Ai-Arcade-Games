import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/settings/byok/test',{method:'POST',body:await readBody(e)}))
