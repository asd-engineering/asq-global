export type BookingResponseBodyType = {
  booking_id: number
  venue_id: number
  space_id: number
  week_number: number
  slot_start: number
  tech_slot_start: number
  slot_end: number
  tech_slot_end: number
  day_number: number
  attendees: number
  reservation_time: number
  order_cancellation_time: number
  is_reservation_extended: boolean
  is_discount_applied: boolean
  offer_validity_time: number
  booking_status: string
  booking_type: string
  meeting_name: string
  meeting_description: string
  is_visible: boolean
}

const bookingResponse: string[] = [
  'booking_id',
  'venue_id',
  'space_id',
  'week_number',
  'slot_start',
  'tech_slot_start',
  'slot_end',
  'tech_slot_end',
  'day_number',
  'attendees',
  'reservation_time',
  'order_cancellation_time',
  'is_reservation_extended',
  'is_discount_applied',
  'offer_validity_time',
  'booking_status',
  'booking_type',
  'meeting_name',
  'meeting_description',
  'is_visible',
]

export default bookingResponse
