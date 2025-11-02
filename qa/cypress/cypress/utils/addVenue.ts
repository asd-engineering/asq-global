import getToken from '@/utils/getToken'
import cFetch from '@/utils/cFetch'
import { VenueBodyType } from '@/data/venueBody'

const addVenue = async (body: VenueBodyType) => {
  return cFetch({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${await getToken()}`,
    },
    url: 'api/venue',
    body,
    failOnStatusCode: false,
  })
}

export default addVenue
