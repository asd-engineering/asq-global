import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const activateSpace = (
  accessToken: string,
  spaceId: number,
  isActive = true,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/space/${spaceId}`,
    body: { is_active: isActive },
    failOnStatusCode: false,
  })

export default activateSpace
