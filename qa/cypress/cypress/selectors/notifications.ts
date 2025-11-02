const selectors: Record<string, string> = {
  notificationInfo:
    '.notification-events__list .notification .notification__info',
  bookingID:
    '.notification-events__list .notification .notification__booking-id',
  infoType: '.notification-events__list .notification .notification__info-type',
  counter:
    '.notification-events-header__title .notification-events-header__counter',
  actionBookingID: '.action-notification__booking-id',
  action: '.action-notification',
  notificationBlock: '.notification-events__list .notification',
  headerTitle: '.notification-events-header__title h3',
  continueButton: '.ui-button > span',
  notificationNotExist: '.vendor-notifications__not-found-title',
  activateSpaceNotification: 'notifications.action.type.space_activated',
  payoutDetails: 'notifications.action.type.payout_details_submitted',
  organisationDetails: 'notifications.action.type.update_organisation_details',
  locationDetails: 'notifications.action.type.update_location_details',
  spaceDetails: 'notifications.action.type.update_space_details',
  requestApproveHostEmailLocales:
    'email_engine.prospect_request_approved_for_host.title',
  requestApproveCustomerEmailLocales:
    'email_engine.prospect_request_created_for_customer.title',
  prospectRequestUnsubscribedHostEmailLocales:
    'email_engine.prospect_request_unsubscribed_for_host.title',
  bookingRequestExpireCustomerNotificationLocales:
    'notifications.notification.type.booking_request_expired_for_customer',
  bookingRequestExpireHostNotificationLocales:
    'notifications.notification.type.booking_request_expired_for_host',
}

export default selectors
