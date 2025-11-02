import { backendUrl } from '@/utils/getConfig'
import Chainable = Cypress.Chainable
import Response = Cypress.Response

const addVenueService = (
  accessToken: string,
  id: number,
  // eslint-disable-next-line @typescript-eslint/no-explicit-any
): Chainable<Response<any>> =>
  cy.request({
    method: 'POST',
    headers: {
      Authorization: `Bearer ${accessToken}`,
    },
    url: `${backendUrl}/api/venue/services/bulk`,
    body: {
      venue_id: id,
      venue_services: [
        {
          description: 'test description',
          is_enabled: true,
          is_inventory_enabled: false,
          is_on_demand: false,
          max_inventory: 0,
          order_type: 'PER_PERSON',
          price: 9,
          system_service_id: 19,
          system_service_name: 'lunch',
          vat_rate: 21,
        },
        {
          description: 'test description',
          is_enabled: true,
          is_inventory_enabled: false,
          is_on_demand: false,
          max_inventory: 0,
          order_type: 'STATIC',
          price: 0,
          system_service_id: 10,
          system_service_name: 'scanner',
          vat_rate: 21,
        },
      ],
    },
    failOnStatusCode: false,
  })

export default addVenueService
