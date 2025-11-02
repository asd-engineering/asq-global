import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const getIsValidCoc = (
  accessToken: string,
  cocId: string,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'GET',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/kvk/get_address/${cocId}/`,
    failOnStatusCode: false,
  })

export default getIsValidCoc
