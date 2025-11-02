import getSpaceConfigurations from '@/utils/space-configurations/get'
import chainVenueSpace from '@/utils/chain/venueSpace'
import checkHttpResponse from '@/utils/check/httpResponse'
import spaceConfigurationBody from '@/data/spaceConfigurationBody'
import addSpaceConfiguration from '@/utils/space-configurations/add'

describe('Space configuration', () => {
  let accessToken: string
  let spaceID: number

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    chainVenueSpace(accessToken).then((resp) => {
      spaceID = resp.body[0].space_id
    })
  })

  it('Fetch a list of space configurations', () => {
    getSpaceConfigurations(accessToken, spaceID).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array').to.have.length(1)
    })
  })

  it('Add a new space configuration', () => {
    spaceConfigurationBody.configurations.push({
      configuration_id: 2,
      configuration_type: 'BLOCK',
      is_default: false,
      configuration_price: 0,
      min_guests: 0,
      max_guests: 23,
    })
    addSpaceConfiguration(accessToken, spaceID, spaceConfigurationBody).then(
      (resp) => {
        checkHttpResponse(resp, 201)
        expect(resp.body).to.be.an('array')
        expect(resp.headers['content-type']).to.contain('application/json')
      },
    )
  })
})
