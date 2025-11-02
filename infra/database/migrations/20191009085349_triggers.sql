-- migrate:up
set search_path to asq,public;

create trigger trigger_venue_hash
    before insert on venue
    for each row
    execute procedure unique_venue_hash ();

-- Venue Slug Create
create trigger trigger_venue_slug_create
    before insert on venue
    for each row
    when (NEW.venue_name is not null
    and NEW.venue_slug is null)
    execute procedure set_venue_slug ();

-- Generate chat conversation ID
create trigger trigger_chat_channel_id
    before insert on chat
    for each row
    execute procedure unique_channel_id ();

-- Space URL and reference Create
create trigger trigger_space_calculated_details_create
    before insert on space
    for each row
    when (NEW.space_url is null
    and NEW.space_reference is null
    and NEW.space_name is null)
    execute procedure set_space_calculated_details ();

-- Venue Slug Update
create trigger trigger_venue_slug_update
    after update of venue_name on venue
    for each row
    execute procedure update_venue_slug ();

-- Venue URL Update
create trigger trigger_venue_url_update
    after update of venue_slug on venue
    for each row
    execute procedure update_venue_url ();

-- Venue label status update on the first venue space creation
create trigger trigger_venue_label_status_after_space_creation
    after insert on space
    for each row
    execute procedure change_venue_label_status ();

-- Space space_name Update on every parent venue title change
create trigger trigger_space_name_update
    after update of venue_name on venue
    for each row
    execute procedure update_child_spaces_names ();

-- Space space_url Update on every parent venue url change
create trigger trigger_space_url_update
    after update of venue_url on venue
    for each row
    execute procedure update_child_spaces_urls ();

-- Order ts_customer_approval_dl Update order_state was changed on CUSTOMER_APPROVAL
create trigger trigger_ts_customer_approval_dl_update
    after update of order_state on "order"
    for each row
    when (NEW.order_state = 'CUSTOMER_APPROVAL')
    execute procedure update_ts_customer_approval_dl();

-- Venue spaces deactivation
create trigger trigger_space_label_deactivation
    after update of is_active on venue
    for each row
    when (NEW.is_active is false)
    execute procedure deactivate_space_labels();

-- Notify users when booking request is approved by the vendor
create trigger trigger_booking_request_approved
    after update of order_state on "order"
    for each row
    when (OLD.order_state = 'HOST_APPROVAL' and (NEW.order_state = 'PAYMENT_PENDING' or NEW.order_state = 'PAID'))
    execute procedure notify_booking_request_approved ();

-- Notify users when booking request is declined by the vendor
create trigger trigger_booking_request_declined
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'DECLINED' and NEW.booking_type = 'REQUEST')
    execute procedure notify_booking_request_declined();

-- Update default space configuration flag
create trigger trigger_default_space_configuration
    after insert
    or update on space_configuration
    for each row
    when (NEW.is_default is true)
    execute procedure set_unique_default_space_configuration ();

-- Notify users when order status is changed to "PAID"
create trigger trigger_order_status_paid
    after update of order_status on "order"
    for each row
    when (NEW.order_state = 'PAID'::orderstates and OLD.order_state != 'PAID'::orderstates)
    execute procedure notify_order_paid();

-- Notify users when booking status is changed to "EXPIRED"
create trigger trigger_booking_status_expired
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'EXPIRED' and OLD.order_status <> 'EXPIRED')
    execute procedure notify_booking_expired();

-- Notify users when booking status is changed to "PASSED"
create trigger trigger_booking_status_passed
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'PASSED'::bookingstatuses and OLD.booking_status <> 'PASSED'::bookingstatuses)
    execute procedure notify_booking_passed();

-- Notify host when the direct booking was created by the customer
create trigger trigger_direct_booking_created
    after update of booking_status on booking
    for each row
    when (OLD.booking_status = 'DRAFT' and NEW.booking_status = 'PENDING' and NEW.booking_type = 'DIRECT')
    execute procedure notify_direct_booking_created();

create trigger trigger_booking_cancelled_by_customer
    after update of order_state on "order"
    for each row
    when (
        -- paid booking is closed by guest within the cancellation deadline
        (
            (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates)
            and (NEW.order_status = 'REFUNDED'::orderstatuses)
            and (OLD.order_status != 'REFUNDED'::orderstatuses)
        )
        or
        -- paid booking is closed by guest outside the cancellation deadline
        (
            (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates)
            and (NEW.order_status = 'PAID'::orderstatuses)
            and (OLD.order_status = 'PAID'::orderstatuses)
        )
        or
        -- unpaid booking is cancelled
        (
            (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates)
            and (NEW.order_status = 'CANCELLED'::orderstatuses)
            and (OLD.order_status != 'CANCELLED'::orderstatuses)
        )
    )
    execute procedure notify_booking_cancelled_by_customer();

create trigger trigger_booking_cancelled_by_host
    after update of order_state on "order"
    for each row
    when (
        -- paid booking is closed by host
        (
            (NEW.order_state = 'CLOSED_BY_HOST'::orderstates)
            and (NEW.order_status = 'REFUNDED'::orderstatuses)
            and (OLD.order_status != 'REFUNDED'::orderstatuses)
        )
        or
        -- paid booking is closed by host
        (
            (NEW.order_state = 'CLOSED_BY_HOST'::orderstates)
            and (NEW.order_status = 'PAID'::orderstatuses)
            and (OLD.order_status = 'PAID'::orderstatuses)
        )
        or
        -- unpaid booking is cancelled
        (
            (NEW.order_state = 'CLOSED_BY_HOST'::orderstates)
            and (NEW.order_status = 'CANCELLED'::orderstatuses)
            and (OLD.order_status != 'CANCELLED'::orderstatuses)
        )
    )
    execute procedure notify_booking_cancelled_by_host();

-- Notify when the booking is refunded
create trigger trigger_booking_refunded
    after update of order_state on "order"
    for each row
    when (
        NEW.order_status = 'REFUNDED'::orderstatuses
        and OLD.order_status != 'REFUNDED'::orderstatuses
        and NEW.refunded_total != 0.0
    )
    execute procedure notify_booking_refunded();

-- Notify customer about unpaid booking
create trigger trigger_booking_unpaid
    after update of order_state on "order"
    for each row
    when (NEW.order_state = 'PAYMENT_PENDING' and NEW.order_status = 'PENDING')
    execute procedure notify_booking_unpaid();

create trigger trigger_booking_request_created
    after update of order_status on "order"
    for each row
    when (OLD.order_status = 'DRAFT' and NEW.order_status = 'PENDING' and NEW.order_state = 'HOST_APPROVAL')
    execute procedure notify_booking_request_created();

-- Change customer action `booking_unpaid` to customer notification `booking_expired`
create trigger trigger_change_event_type_expired
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'EXPIRED'::orderstatuses and NEW.order_state = 'EXPIRED'::orderstates)  -- updated line
    execute procedure notify_change_event_type_expired();

create trigger trigger_generate_invoice_id
    before insert on invoice
    for each row
    execute procedure generate_invoice_id ();

create trigger trigger_first_venue_action_card
    after insert on account_organisation_role
    for each row
    when (NEW.role_id = 1)
    execute procedure first_venue_action_card();

create trigger trigger_first_venue_created
    after insert on venue
    for each row
    execute procedure first_venue_created();

create trigger trigger_payout_details_action_card
    after insert on "space"
    for each row
    execute procedure payout_details_action_card();

create trigger trigger_payout_details_submitted
    after insert on organisation_bank
    for each row
    execute procedure payout_details_submitted();

create trigger trigger_space_activated_action_card
    after insert on "space"
    for each row
    execute procedure space_activated_action_card();

create trigger trigger_space_activated
    after update of is_active on "space"
    for each row
    when (NEW.is_active = true)
    execute procedure space_activated();

create trigger trigger_booking_hash
    before insert on booking
    for each row
    execute procedure unique_booking_hash ();

create trigger trigger_venue_label_activation
    -- activate venue label if at least one space is active
    after update of is_active on "space"
    for each row
    when (NEW.is_active is true)
    execute procedure activate_venue_label();

create trigger trigger_venue_label_deactivation
    -- deactivate venue label if all spaces are deactivated
    after update of is_active on "space"
    for each row
    -- here pg_trigger_depth() is utilized to prevent recursive trigger calls
    -- we have trigger_space_label_deactivation which fires on venue label update
    -- example:
    -- deactivate venue label -> trigger will deactivate all child space labels -> for each record
    -- the current trigger will be called again, so it's a recursive unlimited depth stack
    when (NEW.is_active is false and pg_trigger_depth() = 0)
    execute procedure deactivate_venue_label();

create trigger trigger_notification_admin_inserted
    after insert on account
    for each row
    when ( NEW.is_admin is true ) -- new admin user is created
    execute procedure notify_admin_changed();

create trigger trigger_notification_admin_updated
    after update of is_admin on account
    for each row
    when ( NEW.is_admin != OLD.is_admin ) -- admin rights of an existing user changed
    execute procedure notify_admin_changed();

create trigger trigger_calendar_event_uid_insert
    before insert on space_availability
    for each row
    when (NEW.calendar_event_uid is null)
    execute procedure insert_calendar_event_uid();

create trigger trigger_geo_record_inserted
    before insert on geo
    for each row
    execute procedure insert_seo_record();

create trigger trigger_team_member_invitation_event
    after insert on account_organisation_role
    for each row
    when (NEW.role_id = 2)
    execute procedure create_team_member_invitation_event();

create trigger trigger_team_member_invitation_event_performed
    after update on account
    for each row
    when (NEW.first_name <> OLD.first_name or NEW.last_name <> OLD.last_name)
    execute procedure perform_team_member_invitation_event();

create trigger trigger_collection_slug_create
    before insert on collection
    for each row
    when (NEW.collection_name is not null and NEW.slug is null and NEW.collection_hash is null)
    execute procedure set_collection_slug();

create trigger trigger_collection_slug_update
    before update on collection
    for each row
    when (
        NEW.collection_name is not null and NEW.slug is null and NEW.collection_hash is null
        or OLD.collection_name != NEW.collection_name
    )
    execute procedure set_collection_slug();

create trigger trigger_external_calendar_event_expired
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'EXPIRED')
    execute procedure send_calendar_event_removed_callback();

create trigger trigger_external_calendar_event_declined
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'DECLINED' and NEW.booking_type = 'REQUEST')
    execute procedure send_calendar_event_removed_callback();

create trigger trigger_external_calendar_event_paid
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'PAID' and OLD.order_status != 'PAID')
    execute procedure send_calendar_event_status_changed_callback();

create trigger trigger_external_calendar_event_cancelled
    after update of order_state on "order"
    for each row
    when (
        -- paid booking is closed by host
        (
            (NEW.order_state = 'CLOSED_BY_HOST'::orderstates)
            and (NEW.order_status = 'REFUNDED'::orderstatuses)
            and (OLD.order_status != 'REFUNDED'::orderstatuses)
        )
        or
        -- paid booking is closed by guest within the cancellation deadline
        (
            (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates)
            and (NEW.order_status = 'REFUNDED'::orderstatuses)
            and (OLD.order_status != 'REFUNDED'::orderstatuses)
        )
        or
        -- paid booking is closed by guest outside the cancellation deadline
        (
            (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates)
            and (NEW.order_status = 'PAID'::orderstatuses)
            and (OLD.order_status = 'PAID'::orderstatuses)
        )
        or
        -- unpaid booking is cancelled
        (
            (NEW.order_state = 'CLOSED_BY_CUSTOMER'::orderstates or NEW.order_state = 'CLOSED_BY_HOST'::orderstates)
            and (NEW.order_status = 'CANCELLED'::orderstatuses)
            and (OLD.order_status != 'CANCELLED'::orderstatuses)
        )
    )
    execute procedure send_calendar_event_removed_callback();

create trigger trigger_external_calendar_event_passed
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'PASSED')
    execute procedure send_calendar_event_status_changed_callback();

create trigger trigger_external_calendar_event_approved
    after update of order_state on "order"
    for each row
    when (OLD.order_state = 'HOST_APPROVAL' and NEW.order_state = 'PAYMENT_PENDING')
    execute procedure send_calendar_event_status_changed_callback();

create trigger trigger_coupon_used
    after update on rel_account_coupon
    for each row
    when (NEW.times_used <> OLD.times_used)
    execute procedure increment_coupon_usage();

create trigger trigger_booking_status_updated_analytics
    after update of booking_status on booking
    for each row
    when (NEW.booking_status <> OLD.booking_status)
    execute procedure send_booking_status_updated_analytics();

create trigger trigger_space_agenda_sync_on_space_activation
    after update of is_active on "space"
    for each row
    when (NEW.is_active = true)
    execute procedure agenda_sync_action_card();

create trigger trigger_space_agenda_synchronized
    after insert or update on space_calendar
    for each row
    when (NEW.is_synchronized = true)
    execute procedure deactivate_space_agenda_sync_reminder();

create trigger trigger_space_agenda_desynchronized
    after update of is_synchronized on space_calendar
    for each row
    when (NEW.is_synchronized = false)
    execute procedure agenda_sync_action_card();

create trigger trigger_space_agenda_sync_on_space_deactivation
    after update of is_active on "space"
    for each row
    when (NEW.is_active = false)
    execute procedure deactivate_space_agenda_sync_reminder();

create trigger trigger_order_state_updated_analytics
    after update of order_state on "order"
    for each row
    when (
        NEW.order_state <> OLD.order_state
        and
        (NEW.order_state = 'PAYMENT_PENDING'::orderstates or NEW.order_state = 'PAYOUT_PENDING'::orderstates)
    )
    execute procedure send_booking_status_updated_analytics();

create trigger trigger_task_queue_inserted
    after insert on task_queue
    for each row
    execute procedure notify_task_queue_inserted();

create trigger trigger_account_profile_updated
    after update of ts_updated on account
    for each row
    execute procedure notify_profile_details_updated();

create trigger trigger_venue_updated
    after update of ts_updated on venue
    for each row
    execute procedure notify_venue_updated();

create trigger trigger_space_updated
    after update of ts_updated on "space"
    for each row
    execute procedure notify_space_updated();

create trigger trigger_organisation_updated
    after update of ts_updated on organisation
    for each row
    execute procedure notify_organisation_updated();

create trigger trigger_organisation_rating_decreased
    after update of order_state on "order"
    for each row
    -- when the booking request is expired (ignored by the host
    when (OLD.order_state = 'HOST_APPROVAL'::orderstates and NEW.order_state = 'EXPIRED'::orderstates)
    execute procedure decrease_organisation_rating();

create trigger trigger_organisation_rating_increased
    after update of booking_status on booking
    for each row
    when (NEW.booking_status = 'PASSED'::bookingstatuses and OLD.booking_status != 'PASSED'::bookingstatuses)
    execute procedure increase_organisation_rating();

create trigger trigger_report_user_notifications_changed
    after insert or update on event_notification
    for each row
    execute procedure notify_user_notifications_counter_changed();

create trigger trigger_space_soft_deleted
    after update of is_deleted on "space"
    for each row
    execute procedure remove_space_notifications();

create trigger trigger_venue_soft_deleted
    after update of is_deleted on venue
    for each row
    execute procedure remove_venue_notifications();

create trigger trigger_booking_soft_deleted
    after update of is_deleted on booking
    for each row
    execute procedure remove_booking_notifications();

create trigger trigger_space_configuration_updated
    after insert or update on space_configuration
    for each row
    execute procedure update_space_guests_columns();

create trigger trigger_space_configuration_deleted
    after delete on space_configuration
    for each row
    execute procedure update_space_guests_columns();

create trigger trigger_rel_account_coupon_deleted
    after delete on rel_account_coupon
    for each row
    execute procedure update_coupon_times_applied_column();

create trigger trigger_booking_with_coupon_expired
    after update of order_status on "order"
    for each row
    when (NEW.order_status = 'EXPIRED' and OLD.order_status <> 'EXPIRED')
    execute procedure restore_discount_coupon();

create trigger trigger_booking_with_coupon_cancelled
    after update of order_state on "order"
    for each row
    when (NEW.order_state = 'CLOSED_BY_HOST' and OLD.order_state <> 'CLOSED_BY_HOST')
    execute procedure restore_discount_coupon();

create trigger trigger_payout_ready_listener
    after update of order_state on "order"
    for each row
    when (
        NEW.order_state <> OLD.order_state
        and
        NEW.order_state = 'PAYOUT_PENDING'::orderstates
    )
    execute procedure send_payout_ready_analytics();

create trigger trigger_blacklist_updated
    after insert or update on blacklist
    for each row
    execute procedure notify_blacklist_updated();

create trigger trigger_blacklist_deleted
    after delete on blacklist
    for each row
    execute procedure notify_blacklist_updated();

create trigger trigger_before_event_notification_insert
    before insert on event_notification
    for each row
    execute procedure check_event_notification_can_be_inserted();

create trigger trigger_before_task_queue_insert
    before insert on task_queue
    for each row
    execute procedure check_task_queue_can_be_inserted();

-- migrate:down

drop trigger trigger_before_task_queue_insert on task_queue;

drop trigger trigger_before_event_notification_insert on event_notification;

drop trigger trigger_blacklist_deleted on blacklist;

drop trigger trigger_blacklist_updated on blacklist;

drop trigger trigger_payout_ready_listener on "order";

drop trigger trigger_booking_with_coupon_cancelled on "order";

drop trigger trigger_booking_with_coupon_expired on "order";

drop trigger trigger_rel_account_coupon_deleted on rel_account_coupon;

drop trigger trigger_space_configuration_deleted on space_configuration;

drop trigger trigger_space_configuration_updated on space_configuration;

drop trigger trigger_booking_soft_deleted on booking;

drop trigger trigger_venue_soft_deleted on venue;

drop trigger trigger_space_soft_deleted on "space";

drop trigger trigger_report_user_notifications_changed on event_notification;

drop trigger trigger_organisation_rating_increased on booking;

drop trigger trigger_organisation_rating_decreased on "order";

drop trigger trigger_organisation_updated on organisation;

drop trigger trigger_space_updated on "space";

drop trigger trigger_venue_updated on venue;

drop trigger trigger_account_profile_updated on account;

drop trigger trigger_task_queue_inserted on task_queue;

drop trigger trigger_order_state_updated_analytics on "order";

drop trigger trigger_space_agenda_sync_on_space_deactivation on space_label;

drop trigger trigger_space_agenda_desynchronized on space_calendar;

drop trigger trigger_space_agenda_synchronized on space_calendar;

drop trigger trigger_space_agenda_sync_on_space_activation on space_label;

drop trigger trigger_booking_status_updated_analytics on booking;

drop trigger if exists trigger_coupon_used on rel_account_coupon;

drop trigger trigger_external_calendar_event_approved on "order";

drop trigger trigger_external_calendar_event_passed on booking;

drop trigger trigger_external_calendar_event_cancelled on "order";

drop trigger trigger_external_calendar_event_paid on "order";

drop trigger trigger_external_calendar_event_declined on booking;

drop trigger trigger_external_calendar_event_expired on "order";

drop trigger trigger_collection_slug_update on collection;

drop trigger trigger_collection_slug_create on collection;

drop trigger trigger_team_member_invitation_event_performed on account;

drop trigger trigger_team_member_invitation_event on account_organisation_role;

drop trigger trigger_geo_record_inserted on geo;

drop trigger trigger_calendar_event_uid_insert on space_availability;

drop trigger trigger_notification_admin_updated on account;

drop trigger trigger_notification_admin_inserted on account;

drop trigger trigger_venue_label_deactivation on space_label;

drop trigger trigger_venue_label_activation on space_label;

drop trigger trigger_booking_hash on booking;

drop trigger trigger_space_activated on space_label;

drop trigger trigger_space_activated_action_card on space;

drop trigger trigger_payout_details_submitted on organisation_bank;

drop trigger trigger_payout_details_action_card on "space";

drop trigger trigger_first_venue_created on venue;

drop trigger trigger_first_venue_action_card on account_organisation_role;

drop trigger trigger_generate_invoice_id on invoice;

drop trigger trigger_venue_hash on venue;

drop trigger trigger_chat_channel_id on chat;

drop trigger trigger_venue_slug_create on venue;

drop trigger trigger_venue_slug_update on venue;

drop trigger trigger_space_name_update on venue;

drop trigger trigger_venue_url_update on venue;

drop trigger trigger_space_url_update on venue;

drop trigger trigger_space_calculated_details_create on "space";

drop trigger trigger_ts_customer_approval_dl_update on "order";

drop trigger trigger_space_label_deactivation on venue_label;

drop trigger trigger_booking_request_approved on "order";

drop trigger trigger_booking_request_declined on booking;

drop trigger trigger_default_space_configuration on space_configuration;

drop trigger trigger_venue_label_status_after_space_creation on "space";

drop trigger trigger_order_status_paid on "order";

drop trigger trigger_booking_request_created on "order";

drop trigger trigger_booking_status_expired on "order";

drop trigger trigger_booking_status_passed on booking;

drop trigger trigger_direct_booking_created on booking;

drop trigger trigger_booking_cancelled_by_host on "order";

drop trigger trigger_booking_cancelled_by_customer on "order";

drop trigger trigger_booking_refunded on "order";

drop trigger trigger_booking_unpaid on "order";

drop trigger trigger_change_event_type_expired on "order";
