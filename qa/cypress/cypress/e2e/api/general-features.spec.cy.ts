import featureResponse from '@/data/featureResponse'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('General Features', () => {
  let accessToken: string

  before(() => {
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  it('List of available global features', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: 'api/feature/global/',
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(featureResponse)
    })
  })

  it('List of available space features', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: 'api/feature/space/',
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(featureResponse)
    })
  })

  it('List of available venue features', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: 'api/feature/venue/',
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(featureResponse)
    })
  })
})
