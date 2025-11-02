const selectors: Record<string, string> = {
  firstNameInput:
    "div[data-gtm='account_form_first_name_input'] input[type='text']",
  lastNameInput:
    "div[data-gtm='account_form_last_name_input'] input[type='text']",
  footerSaveControl: '.footer-save-control',
  footerSaveLabel: '.footer-save-label',
  phoneInput: 'input[placeholder="Phone number"]',
  organisationDetails: '.organisation-details',
  formInput: '.form-input',
  payoutForm: 'form.finance-payout-form',
  payoutFormInput: 'form.finance-payout-form input',
  teamSection: 'section.team-invitations',
  avatar: '.avatar .avatar-image',
  avatarInput: 'input[type="file"]',
  uploadPhotoButton: '.avatar button',
  payoutInput: '.finance-payout__field input',
  verifiedLabel: '.finance-payout__field div div',
  financeNameErrorMessage: '.finance_iban_name div.error-message',
  financeNumberErrorMessage: '.finance_iban_number div.error-message',
  errorMessage: '.finance-payout__field div.error-message',
  formInputFields: 'form input',
  collectionButton: 'a > .ui-button',
  changeRoleMessage: '.toast-message',
}
export default selectors
