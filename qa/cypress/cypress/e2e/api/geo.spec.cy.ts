import geoResponse from '@/data/geoResponse'
import venueBody, { VenueBodyType } from '@/data/venueBody'
import deleteVenue from '@/utils/venue/delete'
import mockedPlaceID from '@/utils/mockedPlaceID'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import checkHttpResponse from '@/utils/check/httpResponse'
import getGeo from '@/utils/geo/get'
import { backendUrl } from '@/utils/getConfig'

describe('Geo', () => {
  let accessToken: string
  const body: VenueBodyType = {
    ...venueBody,
    place_id: mockedPlaceID(),
  }
  let venueID: number
  let geoID: number

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  it('Fetch a geo information by Geo ID', () => {
    chainOrganisationVenue(accessToken, 'other')
      .then((venue) => {
        venueID = venue.body.venue_id
        geoID = venue.body.geo_id
      })
      .then(() => {
        getGeo(accessToken, geoID).then((resp) => {
          expect(resp.body).to.contain.keys(geoResponse)
        })
      })
  })

  it('Fetch geo information by Place ID', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/geo/place/${body.place_id}/`,
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.contain.keys(geoResponse)
    })
  })

  after(() => {
    deleteVenue(accessToken, venueID).then((response) => {
      cy.log(response.body)
    })
  })
})
