import Chainable = Cypress.Chainable

const setGeo = (lat: number, lng: number): Chainable<undefined> =>
  cy.setLocalStorage('geolocation', JSON.stringify({ lat, lng }))

export default setGeo
