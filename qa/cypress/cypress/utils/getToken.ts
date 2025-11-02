import { backendUrl } from '@/utils/getConfig'
import { userData } from '@/data/base'

async function getToken(): Promise<string> {
  if (getToken.token) {
    return getToken.token
  }
  const resp = await fetch(`${backendUrl}api/account/registration/`, {
    method: 'POST',
    body: JSON.stringify(userData()),
  })
  if (resp.status === 201) {
    const json = await resp.json()
    getToken.token = json.access_token as string
    return getToken.token
  }
  throw new Error('Something was wrong with getting token!')
}

export default getToken
