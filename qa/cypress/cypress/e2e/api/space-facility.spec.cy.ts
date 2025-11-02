import getSpaceFacility from '@/utils/space-facility/get'
import addSpaceBulk from '@/utils/space-facility/add'
import updateBulk from '@/utils/space-facility/update'
import fetchSpaceService from '@/utils/general-services/space'
import chainVenueSpace from '@/utils/chain/venueSpace'
import checkHttpResponse from '@/utils/check/httpResponse'
import spaceFacilityBody from '../../data/spaceFacilityBody'

describe('Space facility', () => {
  let accessToken
  let spaceID = null
  const facilityIds = []
  let venueServiceId = null

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    chainVenueSpace(accessToken).then((space) => {
      spaceID = space.body[0].space_id
    })

    fetchSpaceService(accessToken).then((service) => {
      service.body.map((_service) => {
        if (_service.system_service_type === 'FACILITY') {
          return facilityIds.push(_service.system_service_id)
        }
        return undefined
      })
    })
  })

  it('Fetch new space its default facilities - empty', () => {
    getSpaceFacility(accessToken, spaceID).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body).to.have.lengthOf(0)
    })
  })

  it('Fetch a list of space facilities: 404 Space with ID {space_id} not found', () => {
    getSpaceFacility(accessToken, 9000000).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('New space facilities: empty body', () => {
    addSpaceBulk(accessToken, {}).then((resp) => {
      checkHttpResponse(resp, 201)
    })
  })

  it('New space facilities', () => {
    spaceFacilityBody(spaceID)
    addSpaceBulk(accessToken, spaceFacilityBody(spaceID)).then((resp) => {
      checkHttpResponse(resp, 201)
    })
  })

  it('New space facilities: 404', () => {
    addSpaceBulk(accessToken, spaceFacilityBody(99999)).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Update space facilities in bulk', () => {
    getSpaceFacility(accessToken, spaceID).then((resp) => {
      checkHttpResponse(resp, 200)
      venueServiceId = resp.body[0].venue_service_id
      const body = spaceFacilityBody(spaceID)
      body.venue_services[0].venue_service_id = venueServiceId
      delete body.venue_services[0].system_service_id
      updateBulk(accessToken, {
        ...body,
      }).then((response) => {
        checkHttpResponse(response, 200)
      })
    })
  })

  it('Remove venue services', () => {
    updateBulk(accessToken, {
      space_id: spaceID,
      venue_services_to_delete_ids: [venueServiceId],
    }).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  })
})
