export type SpaceConfigurationBodyForSearch = {
  configurations: {
    configuration_id: number
    configuration_type: string
    is_default: boolean
    configuration_price: number
    min_guests: number
    max_guests: number
  }[]
  label_id: number
}

const spaceConfigurationBodyForSearch: SpaceConfigurationBodyForSearch = {
  configurations: [
    {
      configuration_id: 5,
      configuration_type: 'CIRCLE',
      is_default: true,
      configuration_price: 0,
      min_guests: 20,
      max_guests: 35,
    },
  ],
  label_id: 1,
}

export default spaceConfigurationBodyForSearch
