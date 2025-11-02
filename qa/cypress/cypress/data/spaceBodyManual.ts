export type SpaceBodyManualType = {
  internal_name: string
  space_description: string
  access_instructions: string
  categories: {
    category_id: number
    has_mandatory: boolean
  }[]
  booking_limit: number
  book_before_min_th: number
  cancellation_th: number
  host_approval_th: number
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
  venue_id?: number
}

const spaceBodyManual: SpaceBodyManualType = {
  internal_name: 'Custom internal name only visible for vendor MANUAL',
  space_description: 'Custom space description MANUAL',
  access_instructions: 'On the corner near shopping mall MANUAL',
  categories: [
    {
      category_id: 1,
      has_mandatory: true,
    },
  ],
  booking_limit: 0,
  book_before_min_th: 24,
  cancellation_th: 24,
  host_approval_th: 24,
  space_booking_type: 'MANUAL',
  service_break: 30,
  label_id: 1,
  has_discount: true,
  space_size: 50,
  wifi_name: 'WIFI',
  short_day_price: 20.0,
  half_day_price: 25.0,
  day_price: 30.0,
  full_day_price: 35.0,
  is_afterpay_allowed: false,
}

export default spaceBodyManual
