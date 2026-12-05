export function useMysteryGame(){
  const loadCase=()=> $fetch<any>('/api/games/mystery/case')
  const startGame=()=> $fetch<any>('/api/games/mystery/games',{method:'POST'})
  const action=(gameId:string,body:any)=> $fetch<any>(`/api/games/mystery/games/${gameId}/action`,{method:'POST',body})
  return {loadCase,startGame,action}
}
