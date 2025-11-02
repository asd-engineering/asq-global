import labelResponse from '@/data/labelResponse'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('General Labels', () => {
  let accessToken: string

  before(() => {
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  it('List of available labels', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: 'api/label/',
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body[0]).to.contain.keys(labelResponse)
    })
  })
})
