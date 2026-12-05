export function useQuizGame(){
  const createGame=(topic:string)=> $fetch<any>('/api/games/quiz/games',{method:'POST',body:{topic}})
  const nextRound=(gameId:string)=> $fetch<any>(`/api/games/quiz/games/${gameId}/round`,{method:'POST'})
  const submitAnswer=(gameId:string,choice:number)=> $fetch<any>(`/api/games/quiz/games/${gameId}/answer`,{method:'POST',body:{choice}})
  return {createGame,nextRound,submitAnswer}
}
