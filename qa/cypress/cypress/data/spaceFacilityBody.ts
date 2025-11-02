type VenueServiceType = {
  system_service_id: number
  price: number
  vat_rate: number
  description: string
  max_inventory: number
  is_inventory_enabled: boolean
  is_enabled: boolean
  is_on_demand: boolean
}

export type SpaceFacilityBodyType = {
  space_id: number
  label_id: number
  venue_services: VenueServiceType[]
}

const spaceFacilityBody = (spaceId: number): SpaceFacilityBodyType => ({
  space_id: spaceId,
  label_id: 1,
  venue_services: [
    {
      system_service_id: 1,
      price: 5.0,
      vat_rate: 4,
      description: 'description',
      max_inventory: 4,
      is_inventory_enabled: false,
      is_enabled: true,
      is_on_demand: true,
    },
  ],
})
export default spaceFacilityBody
