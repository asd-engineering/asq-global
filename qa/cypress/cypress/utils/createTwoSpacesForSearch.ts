import { loginUser } from '@/chains/login'
import spaceBody from '@/data/spaceBody'
import spaceBodyManual from '@/data/spaceBodyManual'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import addVenueFeature from '@/utils/venue/addFeature'
import addActivatedSpaceChain from '@/utils/steps/addActivatedSpaceChain'
import venueBody from '@/data/venueBody'
import venueBody2 from '@/data/venueBodyForSearch'
import addSpace from '@/utils/space/add'
import checkHttpResponse from '@/utils/check/httpResponse'
import spaceResponse from '@/data/spaceResponse'
import activateSpace from '@/utils/space/activate'
import addSpaceConfiguration from '@/utils/space-configurations/add'
import spaceConfigurationBody from '@/data/spaceConfigBodyForSearch'
import addSpaceFeature from '@/utils/space/addFeature'
import addVenueService from '@/utils/venue/addService'
import { ProfileType } from '@/data/base'

const createTwoSpaces = (
  user: ProfileType,
  cleanup = true,
  isSocialVenue = false,
  organisationBody = 'default',
) => {
  if (cleanup) {
    cy.backendDB('truncate')
  }
  loginUser(user)
  cy.getTokensByEmail(user.email).then((body) => {
    if (isSocialVenue) {
      venueBody.venue_type = 'SOCIAL'
    }
    chainOrganisationVenue(body.access_token, organisationBody).then(
      (venue) => {
        spaceBody.venue_id = venue.body.venue_id
        spaceBody.label_id = 1
        addVenueFeature(body.access_token, venue.body.venue_id)
        addActivatedSpaceChain(body.access_token, spaceBody)
      },
    )
    chainOrganisationVenue(
      body.access_token,
      organisationBody,
      venueBody2,
    ).then((venue) => {
      spaceBodyManual.venue_id = venue.body.venue_id
      spaceBodyManual.label_id = 1
      let spaceID: number
      addVenueFeature(body.access_token, venue.body.venue_id, '7')
      addVenueService(body.access_token, venue.body.venue_id)
      // Seats configuration for the second space is 2-5 people
      // to test 2 seats search filter
      spaceConfigurationBody.configurations[0].min_guests = 2
      spaceConfigurationBody.configurations[0].max_guests = 5
      addSpace(body.access_token, spaceBodyManual)
        .then((resp) => {
          checkHttpResponse(resp, 201)
          expect(resp.body).to.contain.keys(spaceResponse)
          spaceID = resp.body.space_id
        })
        .then(() => {
          activateSpace(body.access_token, spaceID)
          addSpaceConfiguration(
            body.access_token,
            spaceID,
            spaceConfigurationBody,
          )
          addSpaceFeature(body.access_token, spaceID)
        })
    })
  })
}

export default createTwoSpaces
