import organisationPublicResponse from '@/data/organisationPublicResponse'
import addOrganisationPublic from '@/utils/organisation/addPublic'
import checkHttpResponse from '@/utils/check/httpResponse'
import organisationPublicBody from '@/data/organisationPublicBody'
import getIsValidCoc from '@/utils/coc/get'
import updateOrganisationPublic from '@/utils/organisation/updatePublic'
import { backendUrl } from '@/utils/getConfig'

describe('Organisation', () => {
  let accessToken: string

  before(() => {
    cy.backendDB('truncate')
    cy.getAccessToken().then((_accessToken) => {
      accessToken = _accessToken
    })
  })

  it('Validate Chamber Of Commerce number', () => {
    getIsValidCoc(accessToken, organisationPublicBody.coc).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  })

  it('Get empty body api/organisation/', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/organisation/`,
      failOnStatusCode: false,
      body: {},
    }).then((resp) => {
      checkHttpResponse(resp, 200)
    })
  })

  it('POST empty body api/organisation/public', () => {
    addOrganisationPublic(accessToken, {}, organisationPublicBody.coc).then(
      (resp) => {
        checkHttpResponse(resp, 400)
      },
    )
  })

  it('Add a new organisation', () => {
    addOrganisationPublic(
      accessToken,
      organisationPublicBody,
      organisationPublicBody.coc,
    ).then((resp) => {
      checkHttpResponse(resp, 201)
      expect(resp.body).to.contain.keys(organisationPublicResponse)
    })
  })

  it('Unble to add a duplicated organisation - 409', () => {
    addOrganisationPublic(
      accessToken,
      organisationPublicBody,
      organisationPublicBody.coc,
    ).then((resp) => {
      checkHttpResponse(resp, 409)
    })
  })

  it('Fetch a PUBLIC organisation with current account', () => {
    cy.request({
      method: 'GET',
      headers: {
        Authorization: `Bearer ${accessToken}`,
      },
      url: `${backendUrl}/api/organisation/`,
    }).then((resp) => {
      const expectedResponse = organisationPublicResponse.filter(
        (el) => ['role_id', 'account_id'].indexOf(el) === -1,
      )
      checkHttpResponse(resp, 200)
      expect(resp.body).to.contain.keys(expectedResponse)
    })
  })

  it('PATCH update a public organization successfully (Organisation name and Finance email) - 200', () => {
    updateOrganisationPublic(accessToken, {
      organisation_name: 'UpdateName',
      coc: '71620850',
      vat_number: 'NL123456789B01',
      vat_rate: 21,
      is_finance_coc_geo: true,
      finance_email: 'updatedemail@mail.com',
      finance_place_id: 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
    }).then((resp) => {
      checkHttpResponse(resp, 200)
      expect(resp.body).to.have.property('organisation_name', 'UpdateName')
      expect(resp.body).to.have.property(
        'finance_email',
        'updatedemail@mail.com',
      )
    })
  })
  it('PATCH update a public organization COC number - 404', () => {
    updateOrganisationPublic(accessToken, {
      organisation_name: 'UpdateName',
      coc: '87654321',
      vat_number: 'NL123456789B01',
      vat_rate: 21,
      is_finance_coc_geo: true,
      finance_email: 'updatedemail@mail.com',
      finance_place_id: 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
    }).then((resp) => {
      checkHttpResponse(resp, 404)
    })
  })
  it('PATCH dont have permission to update organisation - 401', () => {
    updateOrganisationPublic({
      organisation_name: 'UpdateName',
      coc: '71620850',
      vat_number: 'NL123456789B01',
      vat_rate: 21,
      is_finance_coc_geo: true,
      finance_email: 'updatedemail@mail.com',
      finance_place_id: 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
    }).then((resp) => {
      checkHttpResponse(resp, 401)
    })
  })
  it('PATCH update a public organization (without COC organisation number) - 400', () => {
    updateOrganisationPublic(accessToken, {
      organisation_name: 'UpdateName',
      vat_number: 'NL123456789B01',
      vat_rate: 21,
      is_finance_coc_geo: true,
      finance_email: 'updatedemail@mail.com',
      finance_place_id: 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
    }).then((resp) => {
      checkHttpResponse(resp, 400)
    })
  })
})
