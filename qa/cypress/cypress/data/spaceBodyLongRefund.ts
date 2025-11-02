import { randomChars } from '@/data/base'

export type SpaceBodyLongYimeRefundType = {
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
}
const spaceBodyLongTimeRefund: SpaceBodyLongYimeRefundType = {
  internal_name: randomChars(),
  space_description: randomChars(),
  access_instructions: randomChars(),
  categories: [
    {
      category_id: 1,
      has_mandatory: true,
    },
  ],
  booking_limit: 100,
  book_before_min_th: 0,
  cancellation_th: 2880, // cancellation with 100% refund not later than 4 months before event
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
}

export default spaceBodyLongTimeRefund
