import addServicesVenueBulk from '@/utils/venue-services/bulk'
import patchServicesVenueBulk from '@/utils/venue-services/patch'
import fetchVenueService from '@/utils/general-services/venue'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('Venue facility', () => {
  let accessToken
  let venueID
  const cateringIds = []
  const facilityIds = []
  let createdFacility
  let createdCatering

  const serviceBody = (id) => ({
    venue_id: venueID,
    venue_services: [
      {
        system_service_id: id,
        price: 1,
        vat_rate: 1,
        description: 'test',
        is_inventory_enabled: true,
        is_enabled: true,
        is_on_demand: true,
      },
    ],
  })

  const venueServiceBody = (
    serviceId,
    _system_service_id,
    _price = 0,
    _vat_rate = 1,
    _description = 'test',
    _max_inventory = 1,
    _is_inventory_enabled = true,
    _is_on_demand = true,
    _is_enabled = true,
  ) => ({
    venue_id: venueID,
    venue_services: [
      {
        system_service_id: _system_service_id,
        venue_service_id: serviceId,
        price: _price,
        vat_rate: _vat_rate,
        description: _description,
        max_inventory: _max_inventory,
        is_inventory_enabled: _is_inventory_enabled,
        is_enabled: _is_enabled,
        is_on_demand: _is_on_demand,
      },
    ],
  })

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  before(() => {
    chainOrganisationVenue(accessToken, 'other').then((venue) => {
      venueID = venue.body.venue_id
    })

    // Acquire service ID's
    fetchVenueService(accessToken).then((service) => {
      // map the id's
      service.body.map((_service) => {
        if (_service.system_service_type === 'CATERING') {
          cateringIds.push(_service.system_service_id)
        }

        if (_service.system_service_type === 'FACILITY') {
          facilityIds.push(_service.system_service_id)
        }

        return undefined
      })
    })
  })

  it('Add a venue facility service by venue ID (bulk endpoint-only)', () => {
    const _body = serviceBody(facilityIds[0])

    addServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.be.an('array').to.not.be.empty
      createdFacility = resp.body
    })
  })

  it('Add a venue catering service by venue ID (bulk endpoint-only)', () => {
    const _body = serviceBody(cateringIds[0])

    addServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.be.an('array').to.not.be.empty
      createdCatering = resp.body
    })
  })

  it('Add venue facility services in bulk: 404 Venue with ID {venue_id} not found', () => {
    const _body = serviceBody(999999)

    addServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Add venue catering services in bulk: 404 Venue with ID {venue_id} not found', () => {
    const _body = serviceBody(999999)

    addServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Fetch a list of services by venue ID', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `/api/venue/${venueID}/services/`,
      failOnStatusCode: false,
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array').to.not.be.empty
    })
  })

  it('Update venue facilities in bulk', () => {
    const _body = venueServiceBody(
      createdFacility[0].venue_service_id,
      createdFacility[0].system_service_id,
    )

    patchServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array').to.not.be.empty
    })
  })

  it('Update venue catering services in bulk', () => {
    const _body = venueServiceBody(
      createdCatering[0].venue_service_id,
      createdCatering[0].system_service_id,
    )

    patchServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array').to.not.be.empty
    })
  })

  it('Delete venue catering services in bulk', () => {
    const _body = {
      venue_id: venueID,
      venue_services_to_delete_ids: [createdCatering[0].venue_service_id],
    }

    patchServicesVenueBulk(accessToken, _body).then((resp) => {
      expect(resp.status).to.eq(204)
    })
  })

  it('Delete venue facility services in bulk', () => {
    const _body = {
      venue_services_to_delete_ids: [createdFacility[0].venue_service_id],
    }

    patchServicesVenueBulk(accessToken, _body).then((resp) => {
      checkHttpResponse(resp, 204) // 202 or 204 ?
    })
  })
})
