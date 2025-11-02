import { baseWOWAmsterdamDetails } from '@/data/settings'

export type OrganisationPublicBodyType = {
  organisation_name: string
  coc: string
  vat_number: string
  vat_rate: number
  is_finance_coc_geo: boolean
  finance_email: string
  finance_place_id: string
}

const organisationPublicBody2: OrganisationPublicBodyType = {
  organisation_name: baseWOWAmsterdamDetails.fullCompanyName,
  coc: baseWOWAmsterdamDetails.cocNumber,
  vat_number: baseWOWAmsterdamDetails.vatNumber,
  vat_rate: baseWOWAmsterdamDetails.vatRate,
  is_finance_coc_geo: true,
  finance_email: baseWOWAmsterdamDetails.financeEmail,
  finance_place_id: baseWOWAmsterdamDetails.financePlaceId,
}

export default organisationPublicBody2
