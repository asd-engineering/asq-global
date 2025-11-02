export type VenueBodyForSearchType = {
  venue_name: string
  venue_description: string
  venue_rules: string
  working_time: {
    week_day: number
    open_time: number
    close_time: number
  }[]
  contact_name: string
  contact_phone: string
  contact_email: string
  allow_customer_catering: boolean
  label_id: number
  venue_type?: 'SOCIAL' | 'BUSINESS'
}

const venueBodyForSearch: VenueBodyForSearchType = {
  venue_name: 'Huge palace with stuuning view at sightseeing location.',
  venue_description: 'Description for new Venue',
  venue_rules: 'Some Venue For Search Rules',
  working_time: [
    {
      week_day: 1,
      open_time: 720,
      close_time: 1290,
    },
    {
      week_day: 2,
      open_time: 720,
      close_time: 1290,
    },
    {
      week_day: 3,
      open_time: 720,
      close_time: 1290,
    },
    {
      week_day: 4,
      open_time: 720,
      close_time: 1290,
    },
    {
      week_day: 5,
      open_time: 720,
      close_time: 1290,
    },
    {
      week_day: 6,
      open_time: 720,
      close_time: 1290,
    },
    {
      week_day: 7,
      open_time: 720,
      close_time: 1290,
    },
  ],
  contact_name: 'John smith',
  contact_phone: '+380 97 402 75 36',
  contact_email: 'john@smith.nl',
  allow_customer_catering: true,
  label_id: 1,
}

export default venueBodyForSearch
