import { backendUrl } from '@/utils/getConfig'
import { OrganisationPublicBodyType } from '@/data/organisationPublicBody'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const _updateOrganisation = (
  accessToken: string,
  orgBody: OrganisationPublicBodyType,
  organisationType: string,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'PATCH',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/organisation/${organisationType}`,
    body: orgBody,
    failOnStatusCode: false,
  })

export default _updateOrganisation
