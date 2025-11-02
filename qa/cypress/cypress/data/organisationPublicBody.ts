import { baseAsqDetails } from '@/data/settings'

export type OrganisationPublicBodyType = {
  organisation_name: string
  coc: string
  vat_number: string
  vat_rate: number
  is_finance_coc_geo: boolean
  finance_email: string
  finance_place_id: string
}

const organisationPublicBody: OrganisationPublicBodyType = {
  organisation_name: baseAsqDetails.fullCompanyName,
  coc: baseAsqDetails.cocNumber,
  vat_number: baseAsqDetails.vatNumber,
  vat_rate: baseAsqDetails.vatRate,
  is_finance_coc_geo: true,
  finance_email: baseAsqDetails.financeEmail,
  finance_place_id: baseAsqDetails.financePlaceId,
}

export default organisationPublicBody
