export type SpaceBodyType = {
  internal_name: string
  space_description: string
  access_instructions: string
  categories: {
    category_id: number
    has_mandatory: boolean
  }[]
  booking_limit: number
  cancellation_th: number
  space_booking_type: string
  service_break: number
  label_id: number
  has_discount: boolean
  space_size: number
  wifi_name: string
  short_day_price: number
  half_day_price: number
  day_price: number
  full_day_price: number
  is_afterpay_allowed: boolean
  host_approval_th: number
  venue_id?: number
  discount_percentage?: number
}

const spaceBody: SpaceBodyType = {
  internal_name: 'Custom internal name only visible for vendor',
  space_description: 'Custom space description',
  access_instructions: 'On the corner near shopping mall',
  categories: [
    {
      category_id: 1,
      has_mandatory: true,
    },
  ],
  booking_limit: 100,
  cancellation_th: 1,
  space_booking_type: 'DIRECT', // other option is MANUAL
  service_break: 30,
  label_id: 1,
  has_discount: true,
  space_size: 30,
  wifi_name: 'WIFI',
  short_day_price: 15.0,
  half_day_price: 20.0,
  day_price: 25.0,
  full_day_price: 30.0,
  is_afterpay_allowed: false,
  host_approval_th: 24,
}

export default spaceBody
