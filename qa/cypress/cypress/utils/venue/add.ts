import { backendUrl } from '@/utils/getConfig'
import { VenueBodyType } from '@/data/venueBody'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const addVenue = (
  accessToken: string,
  body: VenueBodyType,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/venue/`,
    body,
    failOnStatusCode: false,
  })

export default addVenue
