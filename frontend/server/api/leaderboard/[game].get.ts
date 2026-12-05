import {gateway} from '../../utils/gateway'
export default defineEventHandler(async e=>gateway(e,'/leaderboard/'+getRouterParam(e,'game')))
