import { onboarding } from '../../locales/en/en.onboarding.json'

const selectors: Record<string, string> = {
  header: '.onboarding h1',
  enterName: `.form-input input[placeholder="${onboarding.organisation_details.input_placeholder_organisation_name}"]`,
  label: '.form-input .label',
  enterEmail: `.form-input input[placeholder="${onboarding.organisation_details.input_placeholder_finance_email}"]`,
  button: '.onboarding button',
  checkbox: '.email-checkbox img',
  dropdownList: '.select',
  CoCInput: `.form-input input[placeholder="${onboarding.organisation_details.input_placeholder_coc_number}"]`,
  addressInput: 'div:nth-child(4) > label > div.input-group > input[type=text]',
  vatNumberInput: `.form-input input[placeholder="${onboarding.organisation_details.input_placeholder_vat_number}"]`,
  billingAddress: `.form-input input[placeholder="${onboarding.organisation_details.input_placeholder_finance_address}"]`,
  modalHeader: '.modal h1',
  modalInfo: '.modal .info',
  modalButton: '.modal button',
  formInput: '.onboarding-wrapper .form-input',
}

export default selectors
