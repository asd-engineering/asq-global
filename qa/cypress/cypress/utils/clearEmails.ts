import { mailcatcherUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

// eslint-disable-next-line @typescript-eslint/no-explicit-any
const clearEmails = (): Chainable<Response<any>> => {
  return cy.request({
    method: 'DELETE',
    url: `${mailcatcherUrl}/api/messages/`,
    failOnStatusCode: false,
  })
}

export default clearEmails
