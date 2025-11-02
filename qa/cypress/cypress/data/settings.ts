export const defaultServiceFee = 10

export type BaseOrganisationDetails = {
  fullCompanyName: string
  fullAddress: string
  cocNumber: string
  vatNumber: string
  vatRate: number
  financePlaceId: string
  financeEmail: string
  cityBaseLatitude: number
  cityBaseLongitude: number
  ibanNumber: string
}

export const baseAsqDetails: BaseOrganisationDetails = {
  fullCompanyName: 'ASQ Global B.V.',
  fullAddress: 'Nieuwe Keizersgracht 1A, 1018 DR Amsterdam, Netherlands',
  cocNumber: '71620850',
  vatNumber: 'NL123456789B01',
  vatRate: 21,
  financePlaceId: 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
  financeEmail: 'org@asq.global',
  cityBaseLatitude: 52.3546449,
  cityBaseLongitude: 4.8339211,
  ibanNumber: 'NL59INGB0008513909',
}

// Temporary alias while tests migrate to new naming
export const baseAsqDetails = baseAsqDetails;

export const baseWOWAmsterdamDetails: BaseOrganisationDetails = {
  fullCompanyName: 'Stichting WOW Amsterdam',
  fullAddress: 'Wiltzanghlaan 60 1061 HC Amsterdam',
  cocNumber: '58462562',
  vatNumber: 'NL987654321B02',
  vatRate: 21,
  financePlaceId: 'ChIJm9tMy5cJxkcRTvmesU7WPaM',
  financeEmail: 'org@asq.global',
  cityBaseLatitude: 52.3546449,
  cityBaseLongitude: 4.8339211,
  ibanNumber: 'NL14RABO0144346958',
}
