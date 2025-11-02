import serviceResponse from '@/data/serviceResponse'
import fetchVenueService from '@/utils/general-services/venue'
import fetchSpaceService from '@/utils/general-services/space'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('General Services', () => {
  let accessToken: string

  before(() => {
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  it('List of available venue services', () => {
    fetchVenueService(accessToken).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(serviceResponse)
    })
  })

  it('List of available space services', () => {
    fetchSpaceService(accessToken).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(serviceResponse)
    })
  })
})
