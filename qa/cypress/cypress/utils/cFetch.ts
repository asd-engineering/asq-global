// eslint-disable-next-line @typescript-eslint/no-explicit-any
const cFetch = async (body: any) => {
  return new Cypress.Promise((resolve) => {
    return cy.request(body).then((res) => resolve(res))
  })
}

export default cFetch
