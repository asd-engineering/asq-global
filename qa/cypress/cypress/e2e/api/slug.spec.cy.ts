import checkHttpResponse from '@/utils/check/httpResponse'
import postSlug from '@/utils/slug/postSlug'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import addSpace from '@/utils/space/add'
import spaceResponse from '@/data/spaceResponse'
import spaceBody from '@/data/spaceBody'
import removeLastPathParam from '@/utils/removeLastPathParam'

describe('Slug API', () => {
  let accessToken = null
  let venueID = null
  let spaceUrl = null
  let venueUrl = null

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    chainOrganisationVenue(accessToken, 'other').then((venue) => {
      venueID = venue.body.venue_id
      spaceBody.venue_id = venueID
      spaceBody.label_id = 1
    })
  })

  before(() => {
    addSpace(accessToken, spaceBody).then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.contain.keys(spaceResponse)
      spaceUrl = resp.body.space_url
      venueUrl = removeLastPathParam(spaceUrl)
    })
  })

  it('Get space by slug', () => {
    postSlug(accessToken, spaceUrl).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body.space_url).to.be.eq(spaceUrl)
    })
  })

  it('Get venue by slug', () => {
    postSlug(accessToken, venueUrl).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body.venue_url).to.be.eq(venueUrl)
    })
  })

  it('Get not existent space by slug', () => {
    postSlug(accessToken, `${venueUrl}/99999`).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })
})
