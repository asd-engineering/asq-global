import addSpace from '@/utils/space/add'
import getSpace from '@/utils/space/get'
import getSpaceByVenue from '@/utils/space/getByVenue'
import patchSpace from '@/utils/space/patch'
import deleteSpace from '@/utils/space/delete'
import spaceBody from '@/data/spaceBody'
import spaceResponse from '@/data/spaceResponse'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('Space', () => {
  let accessToken
  let venueID = null
  let labelID = null
  let spaceID = null

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    chainOrganisationVenue(accessToken, 'other').then((venue) => {
      venueID = venue.body.venue_id
      labelID = venue.body.label_id
      spaceBody.venue_id = venueID
    })
  })

  it('Add a new space', () => {
    cy.log(`${venueID}, ${labelID}`)
    addSpace(accessToken, spaceBody).then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.contain.keys(spaceResponse)
      spaceID = resp.body.space_id
    })
  })

  it('Add a new space: 400 Request parameters error', () => {
    addSpace(accessToken, {}).then((resp) => {
      checkHttpResponse(resp, 400)
    })
  })

  it('Fetch a space with specified ID', () => {
    getSpace(accessToken, spaceID).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.contain.keys(
        spaceResponse.filter((el) => !['label_id', 'status'].includes(el)),
      )
    })
  })

  it('Fetch a space with specified ID: 409 Record reading failed', () => {
    getSpace(accessToken, 9999).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Update a space with specified ID', () => {
    patchSpace(accessToken, spaceID, spaceBody).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.contain.keys(
        spaceResponse.filter((el) => !['label_id', 'status'].includes(el)),
      )
    })
  })

  it('Update a space with specified ID: 404 Not found error: Space categories not found', () => {
    patchSpace(accessToken, 9000000, spaceBody).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Fetch a list of venue spaces', () => {
    getSpaceByVenue(accessToken, venueID).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
    })
  })

  it('Fetch a list of venue spaces: 404 Space with ID {space_id} not found', () => {
    getSpaceByVenue(accessToken, 9000000).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Delete a space with specified ID', () => {
    deleteSpace(accessToken, spaceID).then((resp) => {
      checkHttpResponse(resp, 204)
    })
  })

  it('Delete a space with specified ID: 404 Space with ID not found', () => {
    deleteSpace(accessToken, 9000000).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })
})
