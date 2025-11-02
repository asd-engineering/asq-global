import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const addVenueFeature = (
  accessToken: string,
  id: number,
  featureId = '8',
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/venue/feature/bulk`,
    body: {
      venue_id: id,
      label_id: 1,
      feature_ids: [featureId],
    },
    failOnStatusCode: false,
  })

export default addVenueFeature
