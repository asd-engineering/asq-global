import { ProfileType, userData } from '@/data/base'
import checkHttpResponse from '@/utils/check/httpResponse'

const api = {
  auth: {
    login: 'api/account/auth-token/',
    registration: 'api/account/registration/',
    refresh_token: 'api/account/refresh-token/',
    resend_verification: 'api/account/resend-verification/',
  },
}

describe('auth API', () => {
  before(() => {
    cy.backendDB('truncate')
  })

  describe('login/signup', () => {
    const _userData = userData()
    const registrationResponse = [
      'email',
      'email_verified',
      'phone',
      'first_name',
      'last_name',
      'is_subscribed',
    ]
    const registrationRequest = (requestBody: ProfileType) => {
      cy.request({
        method: 'POST',
        url: api.auth.registration,
        failOnStatusCode: false,
        body: requestBody,
      }).then((resp) => {
        checkHttpResponse(resp, 400)
        expect(resp.body).to.contain.keys('status_code')
        expect(resp.body).to.contain.keys('uuid')
        expect(resp.body).to.contain.keys('error_type')
        expect(resp.body).to.contain.keys('entity')
        expect(resp.body).to.contain.keys('text')
        expect(resp.body).to.contain.keys('key')
        expect(resp.body).to.contain.keys('meta')
      })
    }

    it('accepts a reqistration', () => {
      cy.request({
        method: 'POST',
        url: api.auth.registration,
        body: _userData,
        timeout: 5000,
      }).then((resp) => {
        checkHttpResponse(resp, 201)
        expect(resp.body).to.contain.keys(registrationResponse)
      })
    })

    it('does not allow duplicate reqistrations', () => {
      cy.request({
        method: 'post',
        url: api.auth.registration,
        failOnStatusCode: false,
        body: _userData,
        timeout: 5000,
      }).then((resp) => {
        checkHttpResponse(resp, 409)
        expect(resp.body).to.contain.keys('status_code')
        expect(resp.body).to.contain.keys('uuid')
        expect(resp.body).to.contain.keys('error_type')
        expect(resp.body).to.contain.keys('entity')
        expect(resp.body).to.contain.keys('text')
        expect(resp.body).to.contain.keys('key')
        expect(resp.body).to.contain.keys('meta')
        expect(resp.body.error_type).to.include('VALIDATION')
      })
    })

    it('does not allow registration without email', () => {
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { email, ...requestBody } = _userData
      registrationRequest(requestBody as ProfileType)
    })

    it('does not allow registration without the first name', () => {
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { first_name, ...requestBody } = _userData
      registrationRequest(requestBody as ProfileType)
    })

    it('does not allow registration without the last name', () => {
      // eslint-disable-next-line @typescript-eslint/no-unused-vars
      const { last_name, ...requestBody } = _userData
      registrationRequest(requestBody as ProfileType)
    })

    it('does not allow registration with empty email field', () => {
      const requestBody = {
        email: ``,
        first_name: 'test',
        last_name: 'test',
        phone: '',
      }
      registrationRequest(requestBody as ProfileType)
    })

    const loginResponse = ['login', 'is_email']

    it('allows to request token - email', () => {
      cy.request('POST', api.auth.login, { login: _userData.email }).then(
        (resp) => {
          checkHttpResponse(resp, 200)
          expect(resp.body).to.contain.keys(loginResponse)
        },
      )
    })

    it('request to resend verification by phone without number provided', () => {
      cy.request({
        method: 'POST',
        url: api.auth.resend_verification,
        failOnStatusCode: false,
        body: { method: 'phone' },
      }).then((resp) => {
        checkHttpResponse(resp, 400)
      })
    })
  })
})
