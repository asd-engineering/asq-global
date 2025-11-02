type ConfigurationType = {
  configuration_id: number
  configuration_type: string
  is_default: boolean
  configuration_price: number
  min_guests: number
  max_guests: number
}

export type SpaceConfigurationBodyType = {
  configurations: ConfigurationType[]
  label_id: number
}

const spaceConfigurationBody: SpaceConfigurationBodyType = {
  configurations: [
    {
      configuration_id: 1,
      configuration_type: 'BLOCK',
      is_default: true,
      configuration_price: 0,
      min_guests: 0,
      max_guests: 23,
    },
  ],
  label_id: 1,
}

export default spaceConfigurationBody
