/// <reference types="cypress-real-events" />
/* eslint-disable @typescript-eslint/no-unused-vars */
/* eslint-disable no-unused-vars */
import { ToDo } from '@/global'

declare global {
  // eslint-disable-next-line @typescript-eslint/no-namespace
  namespace Cypress {
    // eslint-disable-next-line @typescript-eslint/no-explicit-any
    interface Chainable<Subject = any> {
      /**
       * Custom command to select DOM element by data-cy attribute.
       */
      backendDB(dbType: string): Chainable
      checkElementHasValue(selector: string, value: string): Chainable
      createDiscountCouponSpace(
        spaceId: number,
        couponCode: string,
        discountSize: number,
        isMultiUse: boolean,
        usageLimit: number,
      ): Chainable
      createDiscountCouponVenue(
        venueId: number,
        couponCode: string,
        discountSize: number,
        isMultiUse: boolean,
        usageLimit: number,
      ): Chainable
      expectedFail(testFunction: () => void): Chainable
      fill(value: string): Chainable
      formRequest(
        method: string,
        url: string,
        formData: ToDo,
        accessToken: string,
        done: ToDo,
      ): Chainable
      getAccessToken(): Chainable
      getLoginTokensByEmail(email: string): Chainable
      getTeamMemberVerificationRequestLinkByEmail(email: string): Chainable
      getTokenAndEmail(customerData: ToDo): Chainable
      getTokensByEmail(email: string): Chainable
      getValidationToken(email: string): Chainable
      getValidationTokens(source: string, data: string): Chainable
      i18n(key: string): Chainable
      makeAdmin(): Chainable
      loginAsAdmin(): Chainable
      redisDB(dbType: string): Chainable
      registerUser(userInfo: ToDo): Chainable
      setBookingStatus(bookingId: number, status: string): Chainable
      syncSpaceCalendar(spaceId: string): Chainable
      waitForAction(
        action: () => Chainable,
        url?: string | RegExp,
        method?: string,
      ): Chainable
    }
  }
}
