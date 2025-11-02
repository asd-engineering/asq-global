import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import space, { SpaceBodyType } from '@/data/spaceBody'
import { SpaceBodyManualType } from '@/data/spaceBodyManual'
import addSpace from '@/utils/space/add'
import activateVenue from '@/utils/venue/activate'
import checkHttpResponse from '@/utils/check/httpResponse'
import spaceResponse from '@/data/spaceResponse'
import activateSpace from '@/utils/space/activate'
import addSpaceConfiguration from '@/utils/space-configurations/add'
import spaceConfigurationBody from '@/data/spaceConfigurationBody'
import addVenueFeature from '@/utils/venue/addFeature'
import addVenueService from '@/utils/venue/addService'
import addSpaceFeature from '@/utils/space/addFeature'
import Chainable = Cypress.Chainable

type SpaceBodyTypeExtended =
  | SpaceBodyType
  | (SpaceBodyManualType & {
      venue_id?: number
    })
let spaceID: number

const createVenueWithSpace = (
  email: string,
  organisationBody = 'default',
  spaceBody: SpaceBodyTypeExtended = space,
  withPostPayment = false,
): Chainable<void> => {
  const bodyCopy = { ...spaceBody }

  if (withPostPayment) {
    bodyCopy.is_afterpay_allowed = true
  }

  return cy.getTokensByEmail(email).then((body) => {
    chainOrganisationVenue(body.access_token, organisationBody).then(
      (venue) => {
        bodyCopy.venue_id = venue.body.venue_id
        bodyCopy.label_id = 1
        activateVenue(body.access_token, venue.body.venue_id)
        addVenueFeature(body.access_token, venue.body.venue_id)
        addVenueService(body.access_token, venue.body.venue_id)
        addSpace(body.access_token, bodyCopy)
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
      },
    )
  })
}

export default createVenueWithSpace
