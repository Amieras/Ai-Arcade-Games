export function useKitchenGame(){
  const startJob=async(ingredients:string[],allergies:string[])=>{
    const draft:any=await $fetch('/api/games/kitchen/games',{method:'POST'})
    return await $fetch<any>(`/api/games/kitchen/games/${draft.job_id}/cook`,{method:'POST',body:{ingredients,allergies}})
  }
  const getJob=(jobId:string)=> $fetch<any>('/api/games/kitchen/games/'+jobId)
  return {startJob,getJob}
}
