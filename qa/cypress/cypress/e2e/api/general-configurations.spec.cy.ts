import configurationResponse from '@/data/configurationResponse'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('General Configurations', () => {
  let accessToken: string

  before(() => {
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  it('List of available configurations', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: 'api/configuration',
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(configurationResponse)
    })
  })
})
