import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import activateVenue from '@/utils/venue/activate'
import addVenueFeature from '@/utils/venue/addFeature'
import Chainable = Cypress.Chainable

const createVenueWithoutSpaces = (email): Chainable<void> => {
  return cy.getTokensByEmail(email).then((body) => {
    chainOrganisationVenue(body.access_token).then((venue) => {
      activateVenue(body.access_token, venue.body.venue_id)
      addVenueFeature(body.access_token, venue.body.venue_id)
    })
  })
}
export default createVenueWithoutSpaces
