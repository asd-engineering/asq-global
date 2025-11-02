import { loginUser } from '@/chains/login'
import spaceBody from '@/data/spaceBody'
import chainOrganisationVenue from '@//utils/chain/organisationVenue'
import addVenueFeature from '@//utils/venue/addFeature'
import addActivatedSpaceChain from '@/utils/steps/addActivatedSpaceChain'
import { ProfileType } from '@/data/base'

const createTwoSpaces = (
  user: ProfileType,
  spaceToCreate = spaceBody,
  cleanup = true,
) => {
  if (cleanup) {
    cy.backendDB('truncate')
  }
  loginUser(user)
  const _space = { ...spaceToCreate }
  cy.getTokensByEmail(user.email).then((body) => {
    chainOrganisationVenue(body.access_token).then((venue) => {
      _space.venue_id = venue.body.venue_id
      _space.label_id = 1
      addVenueFeature(body.access_token, venue.body.venue_id)
      addActivatedSpaceChain(body.access_token, _space)
      addActivatedSpaceChain(body.access_token, _space)
    })
  })
}
export default createTwoSpaces
