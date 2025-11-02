'use strict'
const fs = require('fs')
const path = require('path')
const LoadTesting = require('easygraphql-load-tester')

const schema = fs.readFileSync(path.join(__dirname, '../../../../wm-api-docs/schema.graphql'), 'utf8')
const RandomId = () => {
  return Math.floor(Math.random() * 100)
}
const RandomPhone  = () => {
  const prefix = '97'
  const suffix = Math.floor(1000000 + Math.random() * 7000000)
  return `${prefix}${suffix}`
};
const args = {
  specific_booking: {
    booking_id: RandomId()
  },
  specific_venue: {
    venue_id: RandomId()
  },
  phone_validity: {
    input: {
      formatted_number: RandomPhone(),
      region_code: 'UA',
      phone_usage_type: 'LOGIN'
  }
  },
  specific_space: {
    space_id: RandomId()
  },
  space_booking_availability: {
    space_id: 1,
    booking_start: '10:00',
    booking_end: '11:00'
  },
  spaces_availability: {
    space_ids: RandomId(),
    week: 2,
    month: 3,
    year: 2020
  },
  space_bookings_with_date_filter: {
    space_ids: RandomId(),
    week: 2,
    month: 3,
    year: 2020
  },
  check_refund: {
    booking_id: RandomId()
  },
  specific_instance_by_slug: {
    slug: 'test'
  },
  customer_favorite_spaces: {
    first: RandomId(),
    skip: RandomId()
  },
  get_notifications: {
    venue_id: RandomId()
  },
  get_day_overview: {
    venue_id: RandomId()
  },
  search_customer: {
    full_name: "Test Test",
    email: "test@test.com",
    organisation: 'Test Organization'
  },
  bookings_per_month: {
    venue_id: RandomId(),
    month: 4,
    year: 2020
  },
  space_bookings_per_month: {
    space_id: RandomId(),
    month: 4,
    year: 2020
  },
  get_companies: {
    company_name: 'Test'
  },
  venue_services: {
    venue_id: RandomId()
  },
  venue_features:{
    venue_id: RandomId()
  },
  space_service_balance: {
    space_id: RandomId,
    booking_start: 'test',
    booking_end: 'test',
    first: RandomId(),
    skip: RandomId()
  },
  inventory_services: {
    venue_id: RandomId(),
    first: RandomId(),
    skip: RandomId()
  },
  get_chat: {
    booking_id: RandomId(),
    space_id: RandomId(),
    venue_id: RandomId()
  },
  get_booking_invoices_history: {
    booking_id: RandomId()
  },
  get_vendor_tokens: {
    account_id: RandomId()
  }
}

const easyGraphQLLoadTester = new LoadTesting(schema, args)

/* The second parameter is optional, you can leave it empty, if you don't want to pass any options
type K6Options = {
  customQueries?: string[]
  onlyCustomQueries?: boolean
  selectedQueries?: string[]
  queryFile?: boolean
  queryFilePath?: string
  withMutations?: boolean
  vus?: number
  duration?: string
  iterations?: number
  out?: string[]
} */

easyGraphQLLoadTester.k6('./src/tests/backend/graphql/k6.js', {
  selectedQueries: [ "phone_validity" ],
  queryFile: true
})
