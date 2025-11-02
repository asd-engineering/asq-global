import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const addSpaceFeature = (
  accessToken: string,
  spaceId: number,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/space/feature/bulk`,
    body: {
      space_id: spaceId,
      feature_ids: ['12', '13'],
    },
    failOnStatusCode: false,
  })

export default addSpaceFeature
