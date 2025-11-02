import getToken from '@/utils/getToken'
import cFetch from '@/utils/cFetch'

const fetchSpace = async () => {
  return cFetch({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${await getToken()}`,
    },
    url: 'api/feature/space',
  })
}

export default fetchSpace
