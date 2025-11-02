import { mailcatcherUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const getEmails = (): Chainable<Response<any>> => {
  return cy.request({
    method: 'GET',
    url: `${mailcatcherUrl}/api/messages/`,
    failOnStatusCode: false,
  })
}

export default getEmails
