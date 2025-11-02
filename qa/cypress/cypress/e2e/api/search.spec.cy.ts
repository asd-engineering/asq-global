import checkHttpResponse from '@/utils/check/httpResponse'
import find from '@/utils/search/post'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import addSpace from '@/utils/space/add'
import spaceResponse from '@/data/spaceResponse'
import spaceBody from '@/data/spaceBody'
import getGeo from '@/utils/geo/get'
import patchSpace from '@/utils/space/patch'
import addSpaceConfiguration from '@/utils/space-configurations/add'
import spaceConfigurationBody from '@/data/spaceConfigurationBody'

describe('Search', () => {
  let accessToken: string
  let venueID: number
  let geoID: number
  let spaceID: number

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    chainOrganisationVenue(accessToken, 'other').then((venue) => {
      venueID = venue.body.venue_id
      geoID = venue.body.geo_id
      spaceBody.venue_id = venueID
      spaceBody.label_id = 1
    })
  })

  before(() => {
    addSpace(accessToken, spaceBody).then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.contain.keys(spaceResponse)
      spaceID = resp.body.space_id
      addSpaceConfiguration(accessToken, spaceID, spaceConfigurationBody).then(
        (_resp) => {
          checkHttpResponse(_resp, 201)
        },
      )
    })
  })

  before(() => {
    patchSpace(accessToken, spaceID, { is_active: true }).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  })

  it('Search in price range as non authorized client', () => {
    find(null, {
      filters: {
        price_from: 0.1,
        price_to: 200,
      },
      search: {
        location: {
          latitude: 52.36595659296441,
          longitude: 4.889274290813437,
        },
      },
    }).then((resp) => {
      expect(resp.body.hits).not.to.have.lengthOf(0)
      resp.body.hits.forEach((venueEntity) =>
        expect(venueEntity.starting_price).to.be.at.most(200),
      )
      checkHttpResponse(resp, 200)
    })
  })

  it('Search in price range as logged in client', () => {
    find(accessToken, {
      filters: {
        price_from: 200,
        price_to: 1000,
      },
      search: {
        location: {
          latitude: 52.36595659296441,
          longitude: 4.889274290813437,
        },
      },
    }).then((resp) => {
      resp.body.hits.forEach((venueEntity) =>
        expect(venueEntity.starting_price).to.be.at.most(1000),
      )
      checkHttpResponse(resp, 200)
    })
  })

  it('Search and filter in impossible price range', () => {
    find(accessToken, {
      filters: {
        price_from: 0.1,
        price_to: 0.2,
      },
      search: {
        location: {
          latitude: 52.36595659296441,
          longitude: 4.889274290813437,
        },
      },
    }).then((resp) => {
      expect(resp.body.hits).to.have.lengthOf(0)
      checkHttpResponse(resp, 200)
    })
  })

  it('Search using latitude and longitude', () => {
    getGeo(accessToken, geoID)
      .then((resp) => {
        find(null, {
          search: {
            location: {
              latitude: resp.body.latitude,
              longitude: resp.body.longitude,
            },
          },
        })
      })
      .then((resp) => {
        expect(resp.body.hits).to.have.length.of.at.least(1)
        expect(resp.body.hits[0].spaces).to.have.length.of.at.least(1)
        checkHttpResponse(resp, 200)
      })
  })
})
