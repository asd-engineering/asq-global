import featureVenue from '@/utils/feature/venue'
import addFeatureVenueBulk from '@/utils/venue-feature/bulk'
import deleteFeatureVenue from '@/utils/venue-feature/delete'
import featureResponse from '@/data/featureResponse'
import chainOrganisationVenue from '@/utils/chain/organisationVenue'
import checkHttpResponse from '@/utils/check/httpResponse'

describe('Venue feature', () => {
  let accessToken
  let venueID
  let labelID
  let featureID
  let featureID2
  let venueAddBody = {}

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

    // Acquire feature ID's
    featureVenue(accessToken).then((feature) => {
      featureID = feature.body[0].feature_id
      featureID2 = feature.body[1].feature_id
    })
  })

  it('Check feature list for <venue_id> is empty', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/${venueID}/feature`,
      failOnStatusCode: false,
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array')
      expect(resp.body).to.have.lengthOf(0)
    })
  })

  it('Fetch a list of venue features: Venue not found', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/9999/feature`,
      failOnStatusCode: false,
    }).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })

  it('Add venue feature: Request parameters error', () => {
    cy.request({
      method: 'POST',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/feature/bulk/`,
      failOnStatusCode: false,
      body: {
        venue_id: venueID,
        label_id: 1,
        feature_ids: [],
      },
    }).then((resp) => {
      checkHttpResponse(resp, 400)
      expect(resp.body.error_type).to.include('VALIDATION')
    })
  })

  it('Add venue feature: Venue with ID {venue_id} not found', () => {
    cy.request({
      method: 'POST',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/feature/bulk/`,
      failOnStatusCode: false,
      body: {
        feature_ids: [featureID],
        venue_id: 9999,
        label_id: labelID,
      },
    }).then((resp) => {
      checkHttpResponse(resp, 404)
      expect(resp.body.error_type).to.include('GENERAL')
    })
  })

  it('Add venue feature', () => {
    cy.request({
      method: 'POST',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `api/venue/feature/bulk/`,
      failOnStatusCode: false,
      body: {
        feature_ids: [featureID],
        venue_id: venueID,
        label_id: labelID,
      },
    }).then((resp) => {
      checkHttpResponse(resp, 201)
    })
  })

  it('Add venue features in bulk', () => {
    venueAddBody = {
      venue_id: venueID,
      feature_ids: [featureID2],
      label_id: labelID,
    }
    addFeatureVenueBulk(accessToken, venueAddBody).then((resp) => {
      checkHttpResponse(resp, 201)
    })
  })

  it('Add venue features in bulk: 409 Record creating failed', () => {
    addFeatureVenueBulk(accessToken, {
      random_value: 1,
      feature_ids: [featureID],
      label_id: 2,
    }).then((resp) => {
      checkHttpResponse(resp, 400)
    })
  })

  it('Fetch all venue features', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `/api/venue/${venueID}/feature/`,
      failOnStatusCode: false,
      body: {
        label_id: labelID,
      },
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.be.an('array').to.not.be.empty
      expect(resp.body).to.be.length(2)
      expect(resp.body[0]).to.contain.keys(featureResponse)
    })
  })

  it('Delete venue feature with specified ID', () => {
    deleteFeatureVenue(accessToken, venueID, [featureID, featureID2]).then(
      (resp) => {
        checkHttpResponse(resp, 204)
      },
    )
  })
})
