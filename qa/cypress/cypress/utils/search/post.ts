import { Nullable } from '@/global'

export type SearchBodyType = {
  filters?: {
    price_from: number
    price_to: number
  }
  search?: {
    location: {
      latitude: number
      longitude: number
    }
  }
}

const find = (accessToken: Nullable<string>, body: SearchBodyType) => {
  const options = {
    method: 'POST',
    headers: {},
    url: 'api/venue/find',
    body,
    failOnStatusCode: false,
  }
  if (accessToken != null) {
    options.headers = {
      Authorization: `Bearer ${accessToken}`,
    }
  }
  return cy.request(options)
}

export default find
