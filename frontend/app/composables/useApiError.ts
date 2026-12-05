export function apiError(error:any,fallback='Something went wrong.'){
  const status=error?.response?.status||error?.statusCode
  const retry=error?.response?.headers?.get?.('Retry-After')||error?.response?.headers?.['retry-after']
  if(status===429&&retry)return `Try again in ${Math.max(1,Number(retry)||1)} seconds.`
  return error?.data?.detail||error?.data?.message||error?.message||fallback
}
