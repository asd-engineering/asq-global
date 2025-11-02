<template>
  <div>
    <div v-if="errorMessage" />
    <BookingPaymentStatus
      v-if="booking && roles.BOOKER"
      :booking="relevantBooking"
      @onStatusChanged="handleChangedStatus"
    />
    <div v-if="booking" class="booking">
      <section v-if="booking.space" class="booking-info">
        <div class="booking-info-content">
          <div class="booking-info__details">
            <div class="booking-info__links">
              <router-link
                class="link-underline"
                target="_blank"
                :to="
                  useGetLocalizedPath(
                    `${VenueRoutes.VENUE}${booking.space.venue.venue_url}`
                  )
                "
              >
                <h1>{{ booking.space.venue.venue_name }}</h1>
              </router-link>
              <span class="booking-info__links__divider">|</span>
              <router-link
                class="link-underline"
                target="_blank"
                :to="
                  useGetLocalizedPath(
                    `${SpaceRoutes.SPACE}${booking.space.space_url}`
                  )
                "
              >
                <h1>{{ booking.space.internal_name }}</h1>
              </router-link>
            </div>
            <p>{{ booking.space.venue.venue_geo.address }}</p>
          </div>
          <div class="booking-info__labels">
            <Label type="outline">
              {{
                $t(
                  `booking.details.labels.status.${relevantBooking.booking_type.toLowerCase()}`
                )
              }}
              <i
                :class="`fa-solid fa-${
                  bookingStatusImages[relevantBooking.booking_type]
                } fa-xs`"
                style="margin-left: 3px"
              ></i>
            </Label>
            <Label
              v-if="relevantBooking && relevantBooking.is_afterpay_requested"
              type="outline"
            >
              {{ $t('booking.details.labels.is_afterpay_requested') }}
            </Label>
          </div>
          <div class="booking-info__calendar">
            <p class="booking-info__calendar__title">
              {{ $t('email_engine.order_paid.add_to_calendar_text') }}
            </p>
            <a
              :href="`https://www.google.com/calendar/render?action=TEMPLATE&sf=true&output=xml&text=${
                booking.meeting_name
              }&dates=${convertUnixToExternalCalendarDate(
                booking.slot_start
              )}/${convertUnixToExternalCalendarDate(
                booking.slot_end
              )}&details=${booking.meeting_description || ''}&location=${
                booking.space.venue.venue_geo.address
              }&ctz=${timezone}&sprop=${SITE_URL}`"
              target="_blank"
            >
              <img
                class="booking-info__calendar__image"
                src="https://media.asq.global/gallery/assets/email/icons8-google-calendar-48_r_qkzHWyj.png"
                alt="Google Calendar"
                title="Google Calendar"
              />
            </a>
            <a
              :href="`https://www.icloud.com/calendar/?action=template&title=${
                booking.meeting_name
              }&location=${booking.space.venue.venue_geo.address}&desc=${
                booking.meeting_description || ''
              }&date=${convertUnixToExternalCalendarDate(
                booking.slot_start
              )}/${convertUnixToExternalCalendarDate(booking.slot_end)}`"
              target="_blank"
            >
              <img
                class="booking-info__calendar__image"
                src="https://media.asq.global/gallery/assets/email/icons8-apple-logo-60_RVeOgPde9.png"
                alt="iCloud Calendar"
                title="iCloud Calendar"
              />
            </a>
            <a
              :href="`https://outlook.office.com/calendar/0/deeplink/compose?body=${
                booking.meeting_description || ''
              }&location=${
                booking.space.venue.venue_geo.address
              }&startdt=${convertUnixToExternalCalendarDate(
                booking.slot_start
              )}&enddt=${convertUnixToExternalCalendarDate(
                booking.slot_end
              )}&subject=${booking.meeting_name}&rru=addevent&path=${SITE_URL}`"
              target="_blank"
            >
              <img
                class="booking-info__calendar__image"
                src="https://media.asq.global/gallery/assets/email/icons8-outlook-calendar-48_BgHTuXYW7.png"
                alt="Microsoft Outlook Calendar"
                title="Microsoft Outlook Calendar"
              />
            </a>
          </div>
          <ListItem v-if="$mq && $mq.phone" class="booking-info__timeslots">
            <template #main-content>
              {{ timeslots }}
            </template>
          </ListItem>
        </div>

        <div
          v-if="
            booking.space &&
            booking.space.space_images &&
            booking.space.space_images[0]
          "
          class="booking-info__image"
        >
          <img
            :src="bookedSpaceImage"
            :srcset="`${bookedSpaceImage}?tr:n-150w 150w,${bookedSpaceImage}?tr=w-300w 300w,${bookedSpaceImage}?tr=w-500w 600w,${bookedSpaceImage}?tr=w-500w 900w,${bookedSpaceImage}?tr=w-500w 1200w`"
            alt="Booked space image"
          />
        </div>
        <template v-if="booking.origin">
          <div class="booking-info__buttons">
            <WMButton
              v-for="(tab, tabIndex) in tabs"
              :key="tabIndex"
              :class="['accent', { active: currentTab === tabIndex }]"
              @click="currentTab = tabIndex"
            >
              <div class="button-booking-status">
                {{
                  tabIndex === 0
                    ? $t('booking.editable.buttons.original')
                    : $t('booking.editable.buttons.updates')
                }}
              </div>
              <div class="button-booking-created">
                {{ `Created ${tab.created} ` }}
              </div>
            </WMButton>
          </div>
        </template>
        <BookingDetailsSummary
          v-if="$mq && !$mq.phone"
          class="booking-info__configurations"
          :booking="booking"
          :tab="currentTab"
        />
      </section>
      <section class="booking-bar">
        <Status :tab="currentTab" :booking="booking" />
        <BookingExpired
          v-if="timeline && timeline.EXPIRED && !roles.VENDOR"
          :booking="relevantBooking"
        />
        <Access :role="UserRoleState.Booker">
          <BookingPay
            v-if="
              timeline && timeline.PAY && !relevantBooking.is_afterpay_requested
            "
            :booking="relevantBooking"
            @moreTimeToPayRequested="onMoreTimeToPayRequested"
          />
        </Access>
        <Access :role="UserRoleState.Vendor">
          <BookingPay
            v-if="
              timeline &&
              (timeline.PAY || timeline.OVERDUE_PAYMENT) &&
              relevantBooking.is_afterpay_requested
            "
            :booking="relevantBooking"
            @moreTimeToPayRequested="onMoreTimeToPayRequested"
          />
        </Access>
        <Access :role="UserRoleState.Vendor">
          <BookingDecision
            v-if="
              timeline &&
              timeline.BOOKING_REQUEST_VENDOR_VIEW &&
              currentTab !== 0
            "
            :booking="booking"
            @approved="refetchBooking('approved')"
            @declined="refetchBooking('declined')"
          />
        </Access>
        <BookingCancelReason
          v-if="booking.cancellation_reason"
          :cancellation-reason="booking.cancellation_reason"
        />

        <Access :role="UserRoleState.Vendor">
          <UserDetails
            v-if="booking.space && booking.space.venue"
            :full="timeline && timeline.USER_INFO"
            :user="userInfo"
            :booking="booking"
            :is-vendor-view="true"
          />
        </Access>
        <Access :role="UserRoleState.Booker">
          <UserDetails
            v-if="booking.space && booking.space.venue"
            :full="timeline && timeline.USER_INFO"
            :user="userInfo"
            :booking="relevantBooking"
          />
        </Access>
        <BookingTimeline v-if="timeline" :timeline="timeline" />
        <ul>
          <template
            v-if="
              roles.BOOKER &&
              booking.origin &&
              booking.order.order_state === OrderStateType.HostApproval &&
              currentTab !== 0
            "
          >
            <BookingCancellation
              v-if="
                timeline &&
                (timeline.CUSTOMER_CANCEL_WITH_REFUND ||
                  timeline.CUSTOMER_CANCEL_WITHOUT_REFUND ||
                  timeline.VENDOR_CANCEL ||
                  timeline.VENDOR_CANCEL_WITH_REFUND ||
                  timeline.VENDOR_POST_PAYMENT_INVOICING)
              "
              class="cancel-booking-changes-button"
              :booking="booking"
              :cancel-mode="2"
            />
            <BookingCancellation
              v-if="
                timeline &&
                (timeline.CUSTOMER_CANCEL_WITH_REFUND ||
                  timeline.CUSTOMER_CANCEL_WITHOUT_REFUND ||
                  timeline.VENDOR_CANCEL ||
                  timeline.VENDOR_CANCEL_WITH_REFUND ||
                  timeline.VENDOR_POST_PAYMENT_INVOICING)
              "
              class="cancel-entire-booking-button"
              :booking="booking"
              :cancel-mode="1"
            />
          </template>
          <template v-else>
            <BookingCancellation
              v-if="
                timeline &&
                (timeline.CUSTOMER_CANCEL_WITH_REFUND ||
                  timeline.CUSTOMER_CANCEL_WITHOUT_REFUND ||
                  timeline.VENDOR_CANCEL ||
                  timeline.VENDOR_CANCEL_WITH_REFUND ||
                  timeline.VENDOR_POST_PAYMENT_INVOICING)
              "
              :booking="relevantBooking"
              :cancel-mode="0"
              @cancelled="refetchBooking"
            />
          </template>
          <ListItem
            v-if="
              roles.BOOKER &&
              timeline &&
              !booking.space.is_prospect &&
              booking.can_be_edited &&
              (timeline.CUSTOMER_CANCEL_WITH_REFUND ||
                timeline.CUSTOMER_CANCEL_WITHOUT_REFUND ||
                timeline.VENDOR_CANCEL ||
                timeline.VENDOR_CANCEL_WITH_REFUND ||
                timeline.VENDOR_POST_PAYMENT_INVOICING)
            "
            class="edit-booking-button"
            icon-class="fa-solid fa-pen-to-square fa-sm"
            :title="$t('booking.details.edit.edit_booking')"
            @click="onBookingEditClick"
          />
          <router-link
            v-if="timeline.FINANCE"
            :to="
              useGetLocalizedPath(
                `${BookingRoutes.BOOKINGS}/${relevantBooking.booking_id}/${FinanceRoutes.FINANCE}`
              )
            "
          >
            <ListItem
              icon-class="fa-solid fa-money-bill-transfer fa-sm"
              :title="$t('finance.title')"
            />
          </router-link>
        </ul>
        <BookingHistory :booking="relevantBooking" />
      </section>
      <Collapse
        v-if="$mq && $mq.phone"
        :title="$t('booking_summary.collapse.title')"
        :heading="$t('booking_summary.collapse.heading')"
      >
        <template v-if="booking.origin">
          <div class="booking-info__buttons">
            <WMButton
              v-for="(tab, tabIndex) in tabs"
              :key="tabIndex"
              :class="['accent', { active: currentTab === tabIndex }]"
              @click="currentTab = tabIndex"
            >
              <div class="button-booking-status">
                {{
                  tabIndex === 0
                    ? $t('booking.editable.buttons.original')
                    : $t('booking.editable.buttons.updates')
                }}
              </div>
              <div class="button-booking-created">
                {{ `Created ${tab.created} ` }}
              </div>
            </WMButton>
          </div>
        </template>
        <BookingDetailsSummary
          class="booking-info__configurations"
          :booking="relevantBooking"
        />
      </Collapse>
    </div>
  </div>
</template>

<script lang="ts">
import {
  defineComponent,
  computed,
  watch,
  ref,
  SetupContext,
  reactive
} from '@vue/composition-api';
import {
  useGetBookingQuery,
  GetBookingQuery,
  GetBookingQueryVariables,
  BookingStatus,
  BookingType,
  UserRoleState,
  OrderItemType,
  OrderStateType,
  SystemServiceType
} from '@/generated-types/graphql.types';
import Label from '@/uikit/Label.vue';
import UserDetails from '@/Booking/components/UserDetails.vue';
import BookingDetailsSummary from '@/Booking/BookingDetails/BookingDetailsSummary.vue';
import BookingCancellation from '@/Booking/components/BookingCancellation.vue';
import BookingTimeline from '@/Booking/components/BookingTimeline.vue';
import BookingPay from '@/Booking/components/BookingPay.vue';
import BookingDecision from '@/Booking/components/BookingDecision.vue';
import BookingCancelReason from '@/Booking/components/BookingCancelReason.vue';
import Access from '@/components/Access.vue';
import useUserRoles, {
  UseUserRolesType
} from '@/shared/composables/useUserRoles';
import { getBookingTimeline } from '@/Booking/utils/bookings';
import {
  unixFormatted,
  useBookingTimeSlots,
  // isDST,
  convertUnixToExternalCalendarDate
} from '@/util/dates';
import BookingExpired from '@/Booking/components/BookingExpired.vue';
import Status from '@/Booking/components/BookingStatus.vue';
import Collapse from '@/uikit/Collapse.vue';
import BookingPaymentStatus from '@/Booking/components/BookingPaymentStatus.vue';
import ListItem from '@/uikit/ListItem.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { BookingRoutes } from '@/Booking/booking.const';
import { SITE_URL } from '@/App.vue';
import { SpaceRoutes } from '@/Space/space.const';
import { VenueRoutes } from '@/Venue/venue.const';
import { FinanceRoutes } from '@/Finance/finance.const';
import { ROUTE_LIST_NAMES } from '@/config/router/appRoutes';
import BookingHistory from '@/Booking/components/BookingHistory.vue';
import { ApolloQueryResult } from 'apollo-client/core/types';
import {
  UseQueryReturn,
  UseQueryOptions
} from '@vue/apollo-composable/dist/useQuery';

const bookingStatusImages: { [P in BookingType]?: string } = {
  DIRECT: 'bolt-lightning',
  REQUEST: 'circle-question'
};

export default defineComponent({
  components: {
    ListItem,
    Label,
    UserDetails,
    BookingTimeline,
    BookingPay,
    Access,
    BookingDecision,
    BookingExpired,
    BookingDetailsSummary,
    BookingCancelReason,
    BookingCancellation,
    Collapse,
    Status,
    BookingPaymentStatus,
    BookingHistory
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const bookingId = ref<number>(+root.$route.params.bookingId);
    const booking = ref<any>(null);

    const getBookingQueryVariables = reactive<GetBookingQueryVariables>({
      id: bookingId.value
    });
    const getBookingQueryOptions = reactive<
      UseQueryOptions<GetBookingQuery, GetBookingQueryVariables>
    >({
      fetchPolicy: 'no-cache'
    });
    const {
      refetch,
      onResult,
      error
    }: UseQueryReturn<GetBookingQuery, GetBookingQueryVariables> =
      useGetBookingQuery(getBookingQueryVariables, getBookingQueryOptions);

    const currentTab = ref<number>(1);
    const roles: UseUserRolesType = useUserRoles();

    const bookedSpaceImage = computed(() => {
      return booking?.value?.space?.space_images[0]?.image_url;
    });

    const relevantBooking = computed(() => {
      return currentTab.value === 1 ? booking.value : booking.value.origin;
    });

    const tabs = computed(() => {
      return [
        {
          created: unixFormatted(booking.value.origin.ts_created, 'D MMM')
        },
        {
          created: unixFormatted(booking.value.ts_created, 'D MMM')
        }
      ];
    });
    const timeslots = computed(
      () => useBookingTimeSlots(relevantBooking.value).value
    );
    const timeline = computed<any>(() => {
      return getBookingTimeline(relevantBooking.value, roles.value?.VENDOR);
    });

    const errorMessage = computed(() => {
      if (error.value)
        globalThis.$router.push({ name: ROUTE_LIST_NAMES.ERRORS.NOT_FOUND });
      return error?.value?.message;
    });

    const refetchBooking = (mode: string = ''): void => {
      if (mode === 'declined' && booking.value.origin) {
        // redirect to the original booking if the change request was declined
        globalThis.$router.push(
          useGetLocalizedPath(
            `${BookingRoutes.BOOKINGS}/${booking.value.origin.booking_id}`
          )
        );
        return;
      }
      refetch({
        id: bookingId.value
      });
    };

    const userInfo = computed(() => {
      return roles.value.VENDOR
        ? {
            givenName: booking?.value?.order?.booker.first_name.concat(
              ' ',
              booking?.value?.order?.booker.last_name
            ),
            phone: booking?.value?.order?.booker.phone,
            email: booking?.value?.order?.booker.email
          }
        : {
            givenName: booking?.value?.order?.vendor.first_name.concat(
              ' ',
              booking?.value?.order?.vendor.last_name
            ),
            phone: booking?.value?.order?.vendor.phone,
            email: booking?.value?.order?.vendor.email
          };
    });
    const onBookingEditClick = (): void => {
      sessionStorage.setItem('bookingId', booking.value.booking_id);
      // const _isDST = isDST(booking.value.slot_start);
      // const query = {
      //   slotEnd: _isDST
      //     ? booking.value.slot_end + 3600
      //     : booking.value.slot_end,
      //   slotStart: _isDST
      //     ? booking.value.slot_start + 3600
      //     : booking.value.slot_start,
      const query = {
        slotEnd: booking.value.slot_end + 3600,
        slotStart: booking.value.slot_start + 3600,
        attendees: booking.value.attendees,
        isDiscountRequested: booking.value.is_discount_applied,
        configuration: booking.value.order.order_items.find(
          service => service.order_item_type === OrderItemType.Configuration
        ).reference_id,
        facilities: booking.value.order.order_items
          .filter(item => {
            return (
              item.order_item_type === OrderItemType.Service &&
              item.service_type === SystemServiceType.Facility
            );
          })
          .map(
            item =>
              `${item.service_name}+${item.reference_id}+${item.quantity}+${item.is_mandatory}+${item.reference_id}`
          ),
        caterings: booking.value.order.order_items
          .filter(item => {
            return (
              item.order_item_type === OrderItemType.Service &&
              item.service_type === SystemServiceType.Catering
            );
          })
          .map(
            item =>
              `${item.service_name}+${item.reference_id}+${item.quantity}+${item.is_mandatory}+${item.reference_id}`
          ),
        editable: true,
        couponDiscount: booking.value.booking_meta?.coupon?.discount_percentage,
        couponId: booking.value.booking_meta?.coupon?.coupon_id
      };
      globalThis.$router.push({
        path: useGetLocalizedPath(
          `${SpaceRoutes.SPACE}${booking.value.space.space_url}`
        ),
        query
      });
      globalThis.$gtm.trackEvent({
        event: 'booking_edit',
        category: 'bookings',
        action: 'booking_edit',
        label: 'Booking edit clicked',
        value: booking?.value?.booking_id,
        noninteraction: false
      });
    };

    onResult((result: ApolloQueryResult<GetBookingQuery>) => {
      if (!result || !result.data) {
        globalThis.$router.push({ name: ROUTE_LIST_NAMES.ERRORS.NOT_FOUND });
      }

      booking.value = result?.data.specific_booking;

      if (booking.value?.replacement?.booking_id) {
        // if there is an active change request, redirect user to the change request
        globalThis.$router.replace({
          path: `/${BookingRoutes.BOOKINGS}/${booking.value.replacement.booking_id}`
        });
        bookingId.value = booking.value.replacement.booking_id;
        refetchBooking();
      }
    });

    watch(
      () => root.$route.params,
      () => {
        bookingId.value = +root.$route.params.bookingId;
        refetchBooking();
      },
      { immediate: true }
    );

    /**
     * Re-fetch booking details when more payment time is requested by the user
     */
    const onMoreTimeToPayRequested = (): void => {
      refetchBooking();
    };

    const handleChangedStatus = () => {
      refetchBooking();
    };

    return {
      bookedSpaceImage,
      booking,
      bookingStatusImages,
      currentTab,
      errorMessage,
      relevantBooking,
      roles,
      tabs,
      timeline,
      timeslots,
      userInfo,
      BookingRoutes,
      BookingStatus,
      BookingType: BookingType,
      FinanceRoutes,
      OrderStateType,
      SITE_URL,
      SpaceRoutes,
      UserRoleState,
      VenueRoutes,
      convertUnixToExternalCalendarDate,
      handleChangedStatus,
      onBookingEditClick,
      onMoreTimeToPayRequested,
      refetchBooking,
      timezone: globalThis.$timezone,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.booking {
  display: flex;

  @media #{var.$small} {
    flex-direction: column;
    margin-top: -90px; // should be fixed more globally
  }

  &-bar {
    padding-right: 24px;
    flex-grow: 0;
    flex-basis: 35%;
    padding-left: 55px;
    @media #{var.$medium} {
      flex-basis: 50%;
    }
    @media #{var.$small} {
      padding: 0;
    }

    & > * {
      margin-bottom: 20px;
    }

    &__cancel {
      display: flex;
      align-items: center;
      justify-content: flex-start;
      cursor: pointer;

      img {
        margin-right: 10px;
      }
    }
    .edit-booking-button {
      cursor: pointer;
    }
  }

  &-info {
    flex-basis: 65%;
    flex-grow: 1;
    border-right: var.$border-1-gray;
    padding-right: 55px;
    @media #{var.$small} {
      margin-top: 10px;
      margin-bottom: 20px;
      padding-right: 0;
      border-right: 0;
      display: flex;
      flex-direction: column-reverse;
    }

    &__timeslots.border::v-deep {
      border-color: var.$dark-1;
    }

    &__buttons {
      display: flex;
      .ui-button {
        display: inherit;
        flex-direction: column;
        border-color: var.$blue-1;
        align-items: flex-start;
        &:first-child {
          margin-right: 8px;
        }
        .button-booking-status {
          @include mixins.font-16px-22lh-Medium;
          font-weight: 600;
          letter-spacing: 0.3px;
          margin-bottom: 1px;
        }
        .button-booking-created {
          @include mixins.font-12px-16lh-Regular;
          color: var.$dark-3;
        }
      }
      .active {
        background-color: var.$blue-1;
        color: var.$white;
        .button-booking-created {
          color: var.$dark-2;
        }
      }
    }

    &__configurations {
      margin-top: 10px;
    }

    &__details {
      p {
        @include mixins.font-16px-22lh-Regular;
        color: var.$dark-2;
        margin-top: 10px;
      }
    }

    &__image {
      margin: 16px 0 20px;
      @media #{var.$small} {
        margin-bottom: 20px;
      }

      img {
        width: 100%;
      }
    }

    &__calendar {
      display: flex;
      align-items: center;
      margin: 16px 0 20px;

      &__title {
        text-align: center;
      }

      &__image {
        width: 25px;
        height: 25px;
        margin-left: 10px;
        text-decoration: none;
        -ms-interpolation-mode: bicubic;
        border: 0;
        display: block;
      }
    }

    &__labels {
      margin-top: 14px;
      display: flex;
      justify-content: flex-start;
      align-items: center;

      & > * {
        margin-right: 8px;
      }
    }

    &__links {
      display: flex;
      align-items: center;

      @media #{var.$small}, #{var.$medium} {
        display: block;
      }

      @media #{var.$large} {
        .link-underline {
          min-width: 50%;
        }
      }

      &__divider {
        font-size: 28px;
        margin: 0 10px;
      }
    }
  }
}
</style>
