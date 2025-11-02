import venueBody, { VenueBodyType } from '@/data/venueBody'
import venueResponse from '@/data/venueResponse'
import addVenue from '@/utils/venue/add'
import deleteVenue from '@/utils/venue/delete'
import mockedPlaceID from '@/utils/mockedPlaceID'
import checkHttpResponse from '@/utils/check/httpResponse'
import organisationPublicBody from '@/data/organisationPublicBody'
import addOrganisationPublic from '@/utils/organisation/addPublic'

describe('Venue', () => {
  let accessToken: string
  let venueID: number
  let organisationID: number
  const body: VenueBodyType = {
    ...venueBody,
    place_id: mockedPlaceID(),
  }

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    addOrganisationPublic(
      accessToken,
      organisationPublicBody,
      organisationPublicBody.coc,
    ).then((res) => {
      organisationID = res.body.organisation_id
    })
  })

  it('Add a new venue', () => {
    if (organisationID) {
      addVenue(accessToken, body).then((resp) => {
        checkHttpResponse(resp, 201)
        expect(resp.body).to.contain.keys(venueResponse)
        venueID = resp.body.venue_id
      })
    } else {
      cy.log('Organisation does not exist yet.')
    }
  })

  it('Fetch a list of venues', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue`,
      failOnStatusCode: false,
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
    })
  })

  it('Venue instance by id (with User instance)', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/${venueID}`,
      failOnStatusCode: false,
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.contain.keys(venueResponse)
    })
  })

  it('Update venue', () => {
    const newBody = { ...body }
    // newBody.place_id = mockedPlaceID()
    newBody.venue_name = 'WILL YOU UPDATE NOW'

    cy.request({
      method: 'PATCH',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/${venueID}`,
      failOnStatusCode: false,
      body: newBody,
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.contain.keys(venueResponse)
    })
  })

  it('Delete a venue with specified ID', () => {
    deleteVenue(accessToken, venueID).then((resp) => {
      checkHttpResponse(resp, 204)
    })
  })

  it('The venue not found 404', () => {
    deleteVenue(accessToken, 9000000).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })
})
