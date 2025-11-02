<template>
  <main>
    <div class="page customer-space-page">
      <!-- eslint-disable vue/no-v-html -->
      <h1
        ref="seoSpaceH1"
        :contenteditable="user && user.is_admin"
        @input="handleAdminInput"
        @keydown="handleKeyDown"
        v-html="spaceSeoDetails.h1"
        class="space-title"
      />
      <!-- eslint-enable -->
      <SectionHero
        :is-space="true"
        :images="spaceImages"
        :space="space"
        @show-images="onShowImages"
      />
      <p v-if="!space.is_active" class="space-inactive">
        {{ $t('space.space_page.not_active') }}
      </p>
      <AddressBar
        :space="space"
        :user="user"
        :space-seo-details="spaceSeoDetails"
        @chat-button-clicked="createChat({ space })"
        @space-visit-button-clicked="
          createChat({
            space,
            chatMessageType: ChatMessageType.SpaceVisitRequested
          })
        "
        @show-map="onMapShow"
        @handle-admin-updates="handleAdminUpdates"
        @handle-key-down="handleKeyDown"
      />
      <div
        class="main-content"
        :class="{ 'mobile-booking': state.isMobileBookingPanel }"
      >
        <div class="main-content-left">
          <div class="organisation-rating">
            <h2 class="rating-title">
              {{ $t('customer.space.organisation_rating.title') }}
            </h2>
            <OrganisationRating
              :organisation-rating="space.organisation_rating.score"
            />
          </div>
          <SectionDateTime
            id="calendar"
            :editable="editable"
            :work-time="space.venue.working_time"
            :space="space"
            :slots="selectedSlots"
          />
          <div id="guests-amount" class="expected-guests-plate">
            <span class="expected-guests-plate-title">
              {{ $t('customer.space.attendees.content_title') }}
            </span>
            <div class="expected-guests-plate-content">
              <div class="content-left">
                <div class="content-title">
                  <i class="fa-solid fa-person fa-xs content-title-icon" />
                  {{ $t('customer.space.attendees.guests') }}
                </div>
                <p class="content-label">
                  Max: {{ bookingSummary.attendees_max }}
                </p>
              </div>
              <IncrementInput
                :expect-quantity="true"
                :inventory-enabled="true"
                :max-inventory="bookingSummary.attendees_max"
                :remaining-inventory="bookingSummary.attendees_max"
                :count-update="bookingSummary.attendees_selected_count"
                :popover-content="
                  space.space_configurations.length > 1
                    ? $t('customer.space.attendees.popover_content')
                    : ''
                "
                :on-count-changed="onCountChanged"
              />
            </div>
            <div
              v-if="state.error.text && state.error.type === 'attendees'"
              class="error"
            >
              {{ $t('customer.space.attendees.error_text') }}
            </div>
          </div>
          <SpaceDetails v-if="space" :space="space" />
          <SpaceActivitiesAccordion :activities="spaceCategories" />
          <p
            v-if="space.venue.venue_type === 'SOCIAL'"
            class="space-social-info"
          >
            <i class="fa-solid fa-globe fa-sm"></i>
            {{ $t('venue.social_venue.title', { n: space.venue.venue_name }) }}
            <span
              class="space-social-info-link"
              @click="modalSocialStatus = true"
            >
              {{ $t('venue.social_venue.read_more_link') }}
            </span>
          </p>
          <SocialLocationModal
            v-model="modalSocialStatus"
            @close="modalSocialStatus = false"
          />
          <SpaceFacilities
            ref="spaceFacilitiesComponent"
            :space-service-balance="spaceServiceBalance"
            :has-slots-been-selected="hasSlotsBeenSelected"
            :space-services="spaceServices"
            :venue-services="venueServices"
            :booking-summary="bookingSummary"
            :remove-item-callback="onRemoveEvent"
            :update-item-callback="onUpdateEvent"
          />
          <SpaceFeatures :space-features="spaceFeatures" />
          <SpaceConfigurations
            :space-configurations="spaceConfigurations"
            :booking-summary="bookingSummary"
            @configurationUpdated="updateConfiguration"
          />
          <SpaceInfo
            class="cancellation-rule"
            :title="$t('customer.space.contact.cancel_rule.title')"
            :description="
              $t('customer.space.contact.cancel_rule.description', {
                hours: space.cancellation_th
              })
            "
          >
          </SpaceInfo>

          <div id="map">
            <SectionLocation
              v-if="showMap"
              :venue="space.venue"
              @structured-data-ready="injectData"
            />
          </div>
          <SectionNearby :space="space" :venue="space.venue" />

          <VenueRules
            v-if="space.venue.venue_rules"
            :venue="space.venue"
            :is-space-page="true"
          />

          <span
            v-observe-visibility="{
              callback: onSpaceTagsVisible,
              once: true
            }"
          />
          <TagsList
            v-if="spaceTagsVisible"
            :city="space.venue.venue_geo.city"
            :slug="space.space_url"
            reference="space"
          />
          <section class="space-page__seo">
            <div
              v-for="(extra, index) in spaceSeoDetails.extraSeo"
              :key="index"
            >
              <h2 class="space-page__seo-title">{{ extra.title }}</h2>
              <!-- eslint-disable vue/no-v-html -->
              <p class="space-page__seo-text" v-html="extra.description" />
              <!-- eslint-enable -->
            </div>
            <PageFAQ
              v-if="spaceSeoDetails.faqQuestions.length > 0"
              :questions="spaceSeoDetails.faqQuestions"
              @structured-data-ready="injectData"
            />
          </section>
        </div>
        <div
          v-scroll-lock="$mq.phone && state.isMobileBookingPanel"
          class="main-content-right"
        >
          <div class="booking-preview">
            <div
              :class="[
                'booking-preview-top',
                { 'shadow-top': scrollShadow.top }
              ]"
            >
              <div
                v-if="state.isMobileBookingPanel"
                class="booking-preview__heading"
              >
                <h2>{{ $t('booking_summary.collapse.heading') }}</h2>
                <WMButton
                  style="padding: 0"
                  small
                  borderless
                  @click.stop="state.isMobileBookingPanel = false"
                >
                  <i class="fa-solid fa-xmark fa-sm booking-preview__close" />
                </WMButton>
              </div>
              <Coupon
                v-if="!discountApplied"
                :coupon="coupon"
                :space-id="space.space_id"
                :space-disabled="space && !space.is_active"
                :force-apply="forceApplyCoupon"
                @onCouponAction="handleCouponAction"
              />
            </div>
            <div class="booking-preview-wrapper" @scroll="onSummaryScroll">
              <BookingSummary
                :booking-summary="bookingSummary"
                :editable="true"
                @close="state.isMobileBookingPanel = false"
                @removeService="removeService"
              />
            </div>
            <div
              :class="[
                'summary-footer',
                { 'scroll-shadow': scrollShadow.bottom }
              ]"
            >
              <WMButton
                data-gtm="book_now_button"
                class="book-now-button"
                :disabled="
                  !space.is_active ||
                  (user && user.account_state !== UserRoleState.Booker) ||
                  (editable && isRequestBookingUpdateButtonDisabled)
                "
                :icon-class-name="`${
                  space.space_booking_type === SpaceBookingType.Direct &&
                  !discountApplied &&
                  !editable
                    ? 'fa-solid fa-bolt-lightning fa-lg'
                    : 'fa-solid fa-comments-question-check fa-lg'
                }`"
                @click="checkRequiredBookingFields($event)"
              >
                <span v-if="editable" class="book-now-button-label">
                  {{ $t('customer.space.book_preview.request_update') }}
                </span>
                <span
                  v-else-if="
                    space &&
                    space.is_active &&
                    ((user && user.account_state === UserRoleState.Booker) ||
                      !user)
                  "
                  class="book-now-button-label"
                >
                  {{
                    $t(
                      `customer.space.book_preview.${
                        space.space_booking_type === SpaceBookingType.Direct &&
                        !discountApplied
                          ? 'book_now'
                          : 'request_booking'
                      }`
                    )
                  }}
                </span>
                <span
                  v-else-if="
                    space &&
                    space.is_active &&
                    user &&
                    user.account_state !== UserRoleState.Booker
                  "
                  class="book-now-button-label"
                >
                  {{ $t('customer.space.book_preview.select_guest_role') }}
                </span>
                <span v-else class="book-now-button-label">
                  {{ $t('common.space') }}
                  {{ $t('common.activation_status.inactive') }}
                </span>
              </WMButton>
              <WMButton
                data-gtm="copy_link_button"
                class="action-button"
                :color="'accent'"
                icon-class-name="fa-solid fa-share fa-lg"
                @click="editable ? backToOriginal() : copyLink(space.space_id)"
              >
                <span class="action-button-label" style="margin-left: 5px"
                  >{{
                    editable
                      ? $t(
                          'customer.space.book_preview.back_to_original_booking'
                        )
                      : $t('space.side_actions.share_booking_button_text')
                  }}
                </span>
              </WMButton>
              <div v-if="state.error.text" class="error">
                {{ $t(`${state.error.text}`) }}
              </div>
              <SocialDiscount
                v-if="space.has_discount && !coupon"
                :space="space"
                :applied="discountApplied"
                @discountSelected="discountRequested"
              />
              <div v-if="acceptDiscount" id="discount" class="discount-rules">
                <div class="discount-rules__description">
                  {{ space.discount_description }}
                </div>
                <div class="discount-rules__actions">
                  <WMButton
                    small
                    class="green"
                    icon-class-name="fa-solid fa-check fa-sm"
                    @click="discountSelected"
                  >
                    <span style="margin-left: 5px">{{
                      $t('customer.space.book_preview.accept_discount')
                    }}</span>
                  </WMButton>
                  <WMButton
                    small
                    class="accent"
                    icon-class-name="fa-solid fa-xmark fa-sm"
                    @click="acceptDiscount = false"
                  >
                    <span style="margin-left: 5px">{{
                      $t('customer.space.book_preview.cancel_discount')
                    }}</span>
                  </WMButton>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>

      <MobileBookingFooter
        v-if="!state.isMobileBookingPanel"
        :price="bookingSummary.order.order_total || 0"
        @on-show-booking="state.isMobileBookingPanel = true"
      />

      <UnpaidReservationModal
        v-model="state.showUnpaidReservationModal"
        :limit="reservationsLimit"
        @action="checkRequiredBookingFields($event, true)"
      />

      <PreSaveActionModal
        v-model="hasUnfinishedAction"
        :action-type="unfinishedActionType"
        @continuePreSave="continuePreSaveAction"
        @cancelPreSave="cancelPreSaveSpaceAction"
      />

      <BookingConfirmation
        v-model="state.showBookingConfirmationModal"
        :is-prospect-space="space.is_prospect"
        @action="handleSubmit($event)"
        @close="state.showBookingConfirmationModal = false"
      />
    </div>
    <SaveFooter
      v-if="user && user.is_admin"
      :on-revert="onRevertChanges"
      :on-save="onSaveChanges"
      :on-close="onClose"
      :is-changed="hasChanges"
      :is-saved="isSaved"
      :page="'space'"
    />
  </main>
</template>

<script lang="ts">
import { dateString, generateTimestamp, getToday, isDST } from '@/util/dates';
import {
  computed,
  defineComponent,
  onMounted,
  reactive,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import EventBus from '@/shared/services/eventBus';
import SectionHero from '@/components/SectionHero.vue';
import AddressBar from '@/components/AddressBar.vue';
import SpaceDetails from '@/Space/components/SpaceDetails.vue';
import SectionNearby from '@/components/SectionNearby.vue';
import SectionLocation from '@/components/SectionLocation.vue';
import BookingSummary from '@/Booking/components/BookingSummary.vue';
import TagsList from '@/Tag/TagsList.vue';
import { withAuthMutationHook } from '@/util/hooks';
import { getItemLocalStorage } from '@/util/utils';
import SpaceActivitiesAccordion from '@/Space/components/SpaceActivitiesAccordion.vue';
import SectionDateTime from '@/Space/components/SectionDateTime.vue';
import MobileBookingFooter from '@/Space/components/MobileBookingFooter.vue';
import SocialDiscount from '@/Space/components/SocialDiscount.vue';
import UnpaidReservationModal from '@/Space/components/UnpaidReservationModal.vue';
import SpaceFacilities from '@/Space/components/SpaceFacilities.vue';
import SpaceFeatures from '@/Space/components/SpaceFeatures.vue';
import SpaceConfigurations from '@/Space/components/SpaceConfigurations.vue';
import PreSaveActionModal from '@/shared/components/PreSaveActionModal.vue';
import BookingConfirmation from '@/components/BookingConfirmationModal.vue';
import OrganisationRating from '@/components/OrganisationRating.vue';
import {
  Coupon as CouponType,
  Maybe,
  OrderItemType,
  Space,
  SystemServiceType,
  useCreateBookingMutation,
  UserRoleState,
  useSpaceServicesAvailabilityQuery,
  useGetBookingQuery,
  GetBookingQuery,
  GetBookingQueryVariables,
  SpaceBookingType,
  ChatMessageType,
  UpdateSpaceSeoDetailsMutationVariables,
  UpdateSpaceSeoDetailsMutation,
  useUpdateSpaceSeoDetailsMutation,
  SpaceCategory,
  SpaceConfiguration,
  SpaceFeature,
  SpaceSeoDetails
} from '@/generated-types/graphql.types';
import { UseMutationReturn } from '@vue/apollo-composable/dist/useMutation';
import { ExtractArray } from '@/typings/extracts';
import SpaceInfo from '@/Space/components/SpaceInfo.vue';
import {
  useUserDetailsCompleted,
  UseUserDetailsCompletedType
} from '@/shared/composables/useUserDetailsCompleted';
import { ServerErrors } from '@/util/graphql';
import Coupon from '@/Coupon/Coupon.vue';
import {
  PRE_SAVE_ACTION_TYPES,
  preSaveAction,
  resetPreSaveAction
} from '@/util/preSaveActions';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { SlotsType } from '@/typings/general';
import {
  useBookingCalculations,
  useCopyLink,
  useUpdateQueryParams,
  useSpaceChat
} from '@/Space/space.hooks';
import VenueRules from '@/pages/customer/VenueRules.vue';
import IncrementInput from '@/Space/components/IncrementInput.vue';
import SocialLocationModal from '@/components/SocialLocationModal.vue';
import {
  SpacePageState,
  SpacePageQueryParams,
  BookingSummaryState
} from '@/Space/space.state';
import { UseQueryReturn } from '@vue/apollo-composable/dist/useQuery';
import { BookingRoutes } from '@/Booking/booking.const';
import { Undefined, Nullable } from '@/typings/global';
import PageFAQ from '@/components/PageFAQ.vue';
import SaveFooter from '@/pages/profile/components/SaveFooter.vue';
import { ImageUrl } from '@/components/component.types';
import {
  ExtendedSpaceService,
  ExtendedVenueService,
  SpaceSeoDataType
} from '@/Space/space.types';
import { useToast } from 'vue-toastification/composition';

export default defineComponent({
  name: 'Space',
  components: {
    AddressBar,
    BookingConfirmation,
    BookingSummary,
    Coupon,
    IncrementInput,
    MobileBookingFooter,
    OrganisationRating,
    PageFAQ,
    PreSaveActionModal,
    SaveFooter,
    SectionDateTime,
    SectionHero,
    SectionLocation,
    SectionNearby,
    SocialDiscount,
    SocialLocationModal,
    SpaceActivitiesAccordion,
    SpaceConfigurations,
    SpaceDetails,
    SpaceFacilities,
    SpaceFeatures,
    SpaceInfo,
    TagsList,
    UnpaidReservationModal,
    VenueRules
  },
  props: {
    space: {
      type: Object as () => Space,
      required: true
    },
    spaceImages: {
      type: Array as () => ImageUrl[],
      default: [] as ImageUrl[]
    },
    spaceSeoDetails: {
      type: Object as () => SpaceSeoDataType,
      required: true
    },
    injectData: {
      type: Function as () => (structuredData: any) => void,
      required: true
    }
  },
  setup(props, context: SetupContext) {
    const { root, emit } = context;
    const user = computed(() => globalThis.$store.getters['$_app/user']);
    const spaceFacilitiesComponent = ref<InstanceType<
      typeof SpaceFacilities
    > | null>(null);
    const toast = useToast();

    // Normalized space attributes block start
    const spaceCategories = computed(() => {
      if (!props.space.space_categories) return [] as SpaceCategory[];

      return props.space.space_categories.filter(Boolean) as SpaceCategory[];
    });
    const spaceConfigurations = computed(() => {
      return props.space.space_configurations.filter(
        Boolean
      ) as SpaceConfiguration[];
    });
    const spaceFeatures = computed(() => {
      return props.space.space_features.filter(Boolean) as SpaceFeature[];
    });
    const spaceServices = computed(() => {
      if (!props.space.space_services) return [] as ExtendedSpaceService[];

      return props.space.space_services.filter(
        Boolean
      ) as ExtendedSpaceService[];
    });
    const venueServices = computed(() => {
      if (!props.space.venue.venue_services)
        return [] as ExtendedVenueService[];

      return props.space.venue.venue_services.filter(
        Boolean
      ) as ExtendedVenueService[];
    });
    // Normalized space attributes block end

    const defaultConfiguration = computed(() => {
      return spaceConfigurations.value.find(
        (configuration: SpaceConfiguration) => configuration.is_default
      ) as SpaceConfiguration;
    });
    const spaceConfiguration = ref<SpaceConfiguration>(
      defaultConfiguration.value
    );

    const spaceTagsVisible = ref<boolean>(false);
    const { performAccountFlowAction }: UseUserDetailsCompletedType =
      useUserDetailsCompleted(root);
    const showMap = ref(false);
    const hasSlotsBeenSelected = ref<boolean>(false);
    const editable = ref<boolean>(false);
    const originalCouponDiscount = ref<Nullable<number>>(null);
    const originalCouponId = ref<Nullable<number>>(null);
    const { calculationInput, executeCalculations, onCalculationsDone } =
      useBookingCalculations(context);
    const { updateQueryParams } = useUpdateQueryParams(context);
    const { copyLink } = useCopyLink(context);
    const { createChat } = useSpaceChat(context, performAccountFlowAction);
    const onMapShow = (): void => {
      showMap.value = !showMap.value;

      if (showMap.value) {
        root.$scrollTo('#map');
      }
    };

    const modalSocialStatus = ref<boolean>(false);

    const onCountChanged = (val: number): void => {
      bookingSummary.attendees_selected_count = val;
      updateQueryParams({
        bookingSummary,
        editable: editable.value,
        couponDiscount: originalCouponDiscount.value,
        couponId: originalCouponId.value,
        bookingOrigin: bookingOrigin.value,
        isRequestBookingUpdateButtonDisabled
      });
    };

    const state = new SpacePageState().state;
    const queryParamsClass = new SpacePageQueryParams();
    const queryParams = queryParamsClass.params;
    queryParamsClass.readQuery();
    const bookingSummaryClass = new BookingSummaryState();
    const bookingSummary = bookingSummaryClass.summary;
    const hasUnfinishedAction = ref<boolean>(false);
    const unfinishedActionType = ref<string>('');
    const acceptDiscount = ref<boolean>(false);
    const discountApplied = ref<boolean>(false);
    const coupon = ref<Maybe<CouponType>>(null);
    const forceApplyCoupon = ref<boolean>(false);
    const isReservationsLimitReached = ref<boolean>(false);
    const reservationsLimit = ref<number>(5);
    const selectedSlots = ref<SlotsType>({
      slotFrom: null,
      slotTo: null
    });

    /**
     * Watch selectedSlots value and update booking summary accordingly
     */
    watch(
      () => [selectedSlots.value.slotFrom, selectedSlots.value.slotTo],
      () => {
        if (selectedSlots.value.slotFrom && selectedSlots.value.slotTo) {
          bookingSummary.slot_start = selectedSlots.value.slotFrom;
          bookingSummary.slot_end = selectedSlots.value.slotTo;

          if (selectedSlots.value.slotTo > selectedSlots.value.slotFrom) {
            hasSlotsBeenSelected.value = true;
          }
        }
      },
      { immediate: true }
    );

    const availability = reactive<{ errors: any[] }>({
      errors: []
    });

    const servicesAvailabilityVariables = reactive<{
      space_id: number;
      booking_start: string;
      booking_end: string;
      booking_edit_mode: Nullable<object>;
    }>({
      space_id: 0,
      booking_start: '',
      booking_end: '',
      booking_edit_mode: null
    });

    const servicesAvailabilityOptions = reactive({ enabled: false });
    const { result: services, refetch: refetchServices } =
      useSpaceServicesAvailabilityQuery(
        servicesAvailabilityVariables,
        servicesAvailabilityOptions
      );

    let bookingOrigin = ref(null);
    let isRequestBookingUpdateButtonDisabled = ref<boolean>(false);

    const {
      onResult: getOriginBooking
    }: UseQueryReturn<GetBookingQuery, GetBookingQueryVariables> =
      useGetBookingQuery(
        { id: +sessionStorage.getItem('bookingId') },
        {
          fetchPolicy: 'no-cache',
          enabled: editable.value
        }
      );

    getOriginBooking(result => {
      if (!result?.data?.specific_booking) return;

      const booking = result.data.specific_booking;
      const _isDST = isDST(booking.slot_start);
      // TODO: Fix
      bookingOrigin.value = {
        slotEnd: _isDST ? booking.slot_end + 3600 : booking.slot_end,
        slotStart: _isDST ? booking.slot_start + 3600 : booking.slot_start,
        attendees: booking.attendees,
        isDiscountRequested: booking.is_discount_applied,
        configuration: booking.order.order_items.find(
          service => service.order_item_type === OrderItemType.Configuration
        ).reference_id,
        'facilities[]': booking.order.order_items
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
        'caterings[]': booking.order.order_items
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
        couponDiscount: booking.booking_meta?.coupon?.discount_percentage,
        couponId: booking.booking_meta?.coupon?.coupon_id
      };
      updateQueryParams({
        bookingSummary,
        editable: editable.value,
        couponDiscount: originalCouponDiscount.value,
        couponId: originalCouponId.value,
        bookingOrigin: bookingOrigin.value,
        isRequestBookingUpdateButtonDisabled
      });
    });

    watch(
      () => editable.value,
      () => {
        if (editable.value) {
          servicesAvailabilityVariables.booking_edit_mode = {
            booking_id: +sessionStorage.getItem('bookingId')
          };
        }
      }
    );

    /**
     * Restore booking summary from query params (if any).
     * This is used when user booking editing or when using share booking link.
     */
    const restoreBookingSummaryFromQueryParams = (): void => {
      if (!Object.keys(root.$route.query).length) return;

      discountApplied.value = queryParams.isDiscountRequested;
      editable.value = queryParams.editable;
      originalCouponDiscount.value = queryParams.couponDiscount;
      originalCouponId.value = queryParams.couponId;
      selectedSlots.value.slotFrom = queryParams.slotStart;
      selectedSlots.value.slotTo = queryParams.slotEnd;

      if (queryParams.configuration) {
        spaceConfiguration.value = spaceConfigurations.value.find(
          (configuration: SpaceConfiguration) =>
            configuration.configuration_id === queryParams.configuration
        ) as SpaceConfiguration;
      }

      if (
        queryParams.attendees &&
        spaceConfiguration.value.max_guests < queryParams.attendees
      ) {
        spaceConfiguration.value =
          (spaceConfigurations.value
            .sort((a, b) => a.max_guests - b.max_guests)
            .find(
              (configuration: SpaceConfiguration) =>
                configuration.max_guests >= queryParams.attendees
            ) as SpaceConfiguration) || spaceConfiguration.value;
      }

      bookingSummary.order.order_items = [];
      setBasicOrderItems();
      queryParams.caterings.forEach(item => {
        bookingSummary.order.order_items.push({
          reference_id: item.referenceId,
          order_item_type: OrderItemType.Service,
          quantity: item.quantity,
          price: null,
          is_mandatory: item.is_mandatory,
          system_service_id: item.system_service_id,
          name: item.service_name,
          service_type: SystemServiceType.Catering
        });
      });

      queryParams.facilities.forEach(item => {
        bookingSummary.order.order_items.push({
          reference_id: item.referenceId,
          order_item_type: OrderItemType.Service,
          quantity: item.quantity,
          price: null,
          is_mandatory: item.is_mandatory,
          system_service_id: item.system_service_id,
          name: item.service_name,
          service_type: SystemServiceType.Facility
        });
      });

      bookingSummary.attendees_selected_count = queryParams.attendees || 0;
    };

    const selectedDay = computed(
      () => globalThis.$store.getters['$_calendar/selectedDay'] || getToday()
    );

    /**
     * When mounted:
     * - restore booking summary from query params (if any)
     * - if URL query params exist - scroll user to the calendar
     * - add calendar listeners
     */
    onMounted(() => {
      restoreBookingSummaryFromQueryParams();
      if (Object.keys(root.$route.query).length) {
        setTimeout(() => {
          root.$scrollTo('#calendar', 1500, {
            offset: -60
          });
        }, 500);
      }

      // Add calendar listeners to update selectedSlots when user selects date/time on calendar
      EventBus.$on('updateBookingStartTime', time => {
        selectedSlots.value.slotFrom = generateTimestamp(
          time,
          selectedDay.value,
          globalThis.$timezone
        );
      });
      EventBus.$on('updateBookingEndTime', time => {
        selectedSlots.value.slotTo = generateTimestamp(
          time,
          selectedDay.value,
          globalThis.$timezone
        );
      });
    });

    /**
     * Watch selected attendees number and remove respective validation error message if any
     */
    watch(
      () => bookingSummary.attendees_selected_count,
      (newValue, oldValue) => {
        if (oldValue === 0 && newValue !== 0) {
          state.error.text = '';
          state.error.type = '';
        }
      },
      { immediate: true }
    );

    /**
     * Watch selected booking slots and initiate preliminary booking calculations fetch
     */
    watch(
      () => [bookingSummary.slot_start, bookingSummary.slot_end],
      (newValue, oldValue) => {
        const [newSlotStart, newSlotEnd] = newValue;
        let [oldSlotStart, oldSlotEnd] = [0, 0];
        if (Array.isArray(oldValue)) {
          [oldSlotStart, oldSlotEnd] = oldValue;
        }

        if (newSlotStart === oldSlotStart && newSlotEnd === oldSlotEnd) return;

        if (newSlotStart && newSlotEnd && newSlotStart !== newSlotEnd) {
          state.error.text = '';
          state.error.type = '';
          const bookingStart = dateString(newSlotStart, globalThis.$timezone);
          const bookingEnd = dateString(newSlotEnd, globalThis.$timezone);

          servicesAvailabilityOptions.enabled = true;
          servicesAvailabilityVariables.space_id = props.space.space_id;
          servicesAvailabilityVariables.booking_start = bookingStart;
          servicesAvailabilityVariables.booking_end = bookingEnd;
          calculationInput.input.booking_start = bookingStart;
          calculationInput.input.booking_end = bookingEnd;

          refetchServices(servicesAvailabilityVariables);
          executeCalculations({
            isDiscountApplied: discountApplied.value,
            couponId: coupon?.value?.coupon_id,
            editable: editable.value,
            bookingSummary,
            couponDiscount: originalCouponDiscount.value,
            bookingOrigin: bookingOrigin.value,
            isRequestBookingUpdateButtonDisabled
          });
        }
      },
      { immediate: true }
    );

    /**
     * Sets basic order items: space and configuration
     */
    const setBasicOrderItems = (): void => {
      // SPACE
      bookingSummary.order.order_items.push({
        reference_id: props.space.space_id,
        order_item_type: OrderItemType.Space,
        quantity: 1,
        price: null
      });

      // CONFIGURATION
      bookingSummary.order.order_items.push({
        reference_id: spaceConfiguration.value.configuration_id,
        order_item_type: OrderItemType.Configuration,
        quantity: 1,
        configuration_type: spaceConfiguration.value.configuration_type,
        price: null
      });
    };

    watch(
      () => props.space,
      () => {
        // Show unfinished action modal
        const preSavedType = localStorage.getItem('preSavedType');
        const preSavedSpace = getItemLocalStorage('preSavedSpace');

        if (
          preSavedType &&
          (preSavedType === PRE_SAVE_ACTION_TYPES.BOOKING ||
            preSavedType === PRE_SAVE_ACTION_TYPES.CHAT ||
            preSavedType === PRE_SAVE_ACTION_TYPES.COUPON_CODE) &&
          preSavedSpace &&
          preSavedSpace.space_id === props.space.space_id
        ) {
          hasUnfinishedAction.value = true;
          unfinishedActionType.value = preSavedType;
        }

        // Send event
        globalThis.$gtm.trackEvent({
          event: 'set_city',
          category: 'geo',
          action: 'space_page_opened',
          label: props.space.venue.venue_geo.city.seo_entity_name,
          value: props.space.venue.venue_geo.city.seo_entity_name,
          noninteraction: true
        });

        const cachedBookingSummary = bookingSummaryClass.getCachedSummary(
          props.space.space_id,
          discountApplied
        );
        if (!cachedBookingSummary) {
          bookingSummary.is_discount_applied = discountApplied.value;
          bookingSummary.is_coupon_applied =
            !!props.space.coupon ||
            (editable.value && originalCouponDiscount.value !== null);
          bookingSummary.discount_rate =
            props.space.coupon?.discount_percentage ||
            (editable.value && originalCouponDiscount.value !== null
              ? originalCouponDiscount.value
              : null) ||
            props.space.discount_percentage ||
            null;
          bookingSummary.space = props.space;
          bookingSummary.attendees_max = spaceConfiguration.value
            .max_guests as number;
          setBasicOrderItems();
        }

        if (props.space.coupon) {
          coupon.value = props.space.coupon;
          discountApplied.value = false;
        }

        if (editable.value && originalCouponDiscount.value !== null) {
          coupon.value = {
            coupon_id: originalCouponId.value,
            discount_percentage: originalCouponDiscount.value
          };
          discountApplied.value = false;
        }
      },
      { immediate: true }
    );

    // mutation to create a booking
    const { mutate } = withAuthMutationHook(useCreateBookingMutation)({
      clientId: 'legacy'
    });

    onCalculationsDone(({ data }) => {
      const calculations = data?.get_booking_preliminary_calculation;

      if (calculations) {
        isReservationsLimitReached.value =
          calculations.is_reservations_limit_reached;
        reservationsLimit.value = calculations.reservations_limit;

        bookingSummary.order.discount_total = calculations.discount;
        bookingSummary.order.order_total_vat_excl = calculations.total_vat_excl;
        bookingSummary.order.order_total = calculations.total_vat_incl;

        const spaceOrderItem = bookingSummary.order.order_items.find(
          item => item.order_item_type === OrderItemType.Space
        );
        if (spaceOrderItem) {
          spaceOrderItem.price =
            calculations.space_price_with_service_fee_vat_excl;
        }

        const configurationOrderItem = bookingSummary.order.order_items.find(
          item => item.order_item_type === OrderItemType.Configuration
        );
        if (configurationOrderItem) {
          configurationOrderItem.price =
            calculations.configuration_price_with_service_fee_vat_excl;
        }

        bookingSummary.total_vat_excl = calculations.total_vat_excl;
        bookingSummary.total = calculations.total_vat_incl;
        bookingSummary.vat_21 = calculations.vat_21;
        bookingSummary.vat_9 = calculations.vat_9;

        calculations.order_items?.forEach(calculatedOrderItem => {
          const orderItem = bookingSummary.order.order_items.find(
            item =>
              item.order_item_type === OrderItemType.Service &&
              item.reference_id === calculatedOrderItem.reference_id
          );
          if (orderItem) {
            orderItem.price =
              calculatedOrderItem.order_item_price_with_service_fee_vat_excl;
          }
        });
      }
    });

    const updateConfiguration = (configuration: SpaceConfiguration): void => {
      bookingSummary.attendees_max = configuration.max_guests as number;
      if (
        bookingSummary.attendees_max < bookingSummary.attendees_selected_count
      ) {
        bookingSummary.attendees_selected_count = bookingSummary.attendees_max;
        root.$scrollTo('#guests-amount', 1000, {
          offset: -100
        });
        toast.error(root.$i18n.t('customer.space.attendees.toast_message'));
      }

      // update configuration type and ID in summary
      const bookingSummaryConfiguration = bookingSummary.order.order_items.find(
        item => item.order_item_type === OrderItemType.Configuration
      );
      if (bookingSummaryConfiguration) {
        bookingSummaryConfiguration.configuration_type =
          configuration.configuration_type;
        bookingSummaryConfiguration.reference_id =
          configuration.configuration_id;
      }

      executeCalculations({
        isDiscountApplied: discountApplied.value,
        couponId: coupon?.value?.coupon_id,
        editable: editable.value,
        bookingSummary,
        couponDiscount: originalCouponDiscount.value,
        bookingOrigin: bookingOrigin.value,
        isRequestBookingUpdateButtonDisabled
      });
    };

    const checkAvailability = (): void => {
      const bookingServices = bookingSummary.order.order_items.filter(
        item => item?.order_item_type === OrderItemType.Service
      );

      let availableServices: any = [];
      servicesAvailabilityOptions.enabled = true;
      servicesAvailabilityVariables.space_id = props.space.space_id;
      servicesAvailabilityVariables.booking_start = dateString(
        bookingSummary.slot_start,
        globalThis.$timezone
      );
      servicesAvailabilityVariables.booking_end = dateString(
        bookingSummary.slot_end,
        globalThis.$timezone
      );
      refetchServices(servicesAvailabilityVariables)?.then(res => {
        availableServices = res?.data?.space_service_balance;
        if (availableServices) {
          bookingServices.forEach(s => {
            let found = availableServices.find(
              service =>
                service.venue_service.system_service_id === s.reference_id &&
                service.remaining_inventory < s.quantity
            );
            if (found) {
              availability.errors.push(found.venue_service.system_service_id);
              const index = bookingSummary.order.order_items.findIndex(
                el =>
                  el?.order_item_type === OrderItemType.Service &&
                  el.reference_id === found.venue_service.system_service_id
              );
              if (index > -1) bookingSummary.order.order_items.splice(index, 1);
            }
          });
          if (availability.errors[0]) {
            root.$scrollTo(`#service-${availability.errors[0]}`, 1500, {
              offset: -100
            });
          }
        }
      });
    };

    const makeBooking = (
      space: Space,
      force: boolean = false,
      bookingIdToCancel?: number
    ) => {
      resetPreSaveAction();
      return () => {
        const data = {
          bookingIdToCancel: bookingIdToCancel,
          forceCancel: force,
          attendees: bookingSummary.attendees_selected_count,
          bookingEnd: dateString(bookingSummary.slot_end, globalThis.$timezone),
          bookingStart: dateString(
            bookingSummary.slot_start,
            globalThis.$timezone
          ),
          isPendingForDiscount: bookingSummary.is_discount_applied,
          spaceId: space.space_id,
          couponId: coupon?.value?.coupon_id,
          orderItems: bookingSummary.order.order_items.map(item => {
            return {
              orderItemType: item.order_item_type,
              quantity: item.quantity,
              referenceId: item.reference_id
            };
          }),
          bookingEditMode: editable.value
            ? {
                bookingId: +sessionStorage.getItem('bookingId')
              }
            : null
        };
        mutate({ input: data }, {})
          .then(res => {
            localStorage.setItem(
              'cachedBookingSummary',
              JSON.stringify(bookingSummary)
            );
            globalThis.$router.push(
              useGetLocalizedPath(
                `${BookingRoutes.BOOKING}/${res?.data?.mutationViewerApiKey?.postApiBookingSpace?.bookingId}`
              )
            );
          })
          .catch(({ graphQLErrors }) => {
            if (graphQLErrors) {
              const error: any = ServerErrors.extractGQLError(graphQLErrors);
              state.error.text = `common.errors.${error?.error.key}`;
              state.error.type = 'graphQLErrors';
              root.$scrollTo('#calendar', 1500, {
                offset: -60
              });
              if (error.error.key === 'booking.inventory_limits_violated') {
                checkAvailability();
              }
            }
          });
      };
    };

    const checkRequiredBookingFields = (event: any, force: boolean = false) => {
      if (force) state.showUnpaidReservationModal = false;
      if (bookingSummary.slot_end === bookingSummary.slot_start) {
        state.error.text = 'customer.space.book_preview.booking_slots_error';
        state.error.type = 'calendar';
        root.$scrollTo('#calendar', 1500, {
          offset: -60
        });
        return;
      }

      if (bookingSummary.attendees_selected_count === 0) {
        state.error.text = 'customer.space.attendees.error_text';
        state.error.type = 'attendees';
        root.$scrollTo('#guests-amount', 1000, {
          offset: -100
        });
        return;
      }

      if (spaceFacilitiesComponent.value) {
        const requiredIds = spaceFacilitiesComponent.value.checkMandatory();
        if (requiredIds.length) {
          state.error.text =
            'common.errors.booking.mandatory_services_violated';
          state.error.type = 'is_mandatory';
          root.$scrollTo(`#service-${requiredIds[0]}`, 1500, {
            offset: -100
          });
          return;
        } else {
          state.error.text = '';
          state.error.type = '';
        }
      }

      // show unpaid reservations modal if user has reached the max reservations limit
      if (isReservationsLimitReached.value && !force) {
        state.showUnpaidReservationModal = true;
        return;
      }

      if (
        props.space.space_booking_type === SpaceBookingType.Direct &&
        !discountApplied.value
      ) {
        handleSubmit(event, force);
      } else {
        state.showBookingConfirmationModal = true;
      }
    };

    const handleSubmit = (event: any, force: boolean = false) => {
      let bookingIdToCancel: Undefined<number>;
      if (typeof event === 'number') {
        bookingIdToCancel = event;
      }
      if (performAccountFlowAction.value) {
        preSaveAction({
          type: PRE_SAVE_ACTION_TYPES.BOOKING,
          space: props.space,
          summary: bookingSummary
        });
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }
      makeBooking(props.space, force, bookingIdToCancel)();
    };

    const continuePreSaveAction = () => {
      if (performAccountFlowAction.value) {
        performAccountFlowAction.value(UserRoleState.Booker);
        return;
      }

      let preSavedType = localStorage.getItem('preSavedType');
      let preSavedSpace = getItemLocalStorage('preSavedSpace');
      let preSavedBookingSummary = getItemLocalStorage(
        'preSavedBookingSummary'
      );
      let preSavedChatType = localStorage.getItem('preSavedChatType');
      if (preSavedBookingSummary) {
        Object.assign(bookingSummary, preSavedBookingSummary);
      }

      if (preSavedType === PRE_SAVE_ACTION_TYPES.BOOKING) {
        makeBooking(preSavedSpace)();
      } else if (preSavedType === PRE_SAVE_ACTION_TYPES.CHAT) {
        createChat({ space: preSavedSpace, chatMessageType: preSavedChatType });
      } else if (preSavedType === PRE_SAVE_ACTION_TYPES.COUPON_CODE) {
        forceApplyCoupon.value = true;
      }
    };

    const cancelPreSaveSpaceAction = () => {
      hasUnfinishedAction.value = false;
      unfinishedActionType.value = '';
      resetPreSaveAction();
    };

    const onUpdateEvent = (
      _: string,
      item: ExtendedSpaceService,
      count: number
    ) => {
      if (availability.errors.includes(item.system_service_id)) {
        const index = availability.errors.findIndex(
          el => el === item.system_service_id
        );
        availability.errors.splice(index, 1);
      }

      const orderItem = {
        order_item_type: OrderItemType.Service,
        quantity: count,
        reference_id: item.system_service_id
      };

      bookingSummary.order.order_items.push({
        ...orderItem,
        price: null,
        is_mandatory: item.is_mandatory,
        name: item.system_service_name,
        system_service_id: item.system_service_id,
        service_type: item.system_service_type
      });

      executeCalculations({
        isDiscountApplied: discountApplied.value,
        couponId: coupon?.value?.coupon_id,
        editable: editable.value,
        bookingSummary,
        couponDiscount: originalCouponDiscount.value,
        bookingOrigin: bookingOrigin.value,
        isRequestBookingUpdateButtonDisabled
      });
    };

    const onRemoveEvent = (
      _: string,
      item: ExtractArray<typeof bookingSummary.order.order_items>
    ) => {
      if (availability.errors.includes(item?.system_service_id)) {
        availability.errors = [];
      }
      // remove service from booking summary
      bookingSummary.order.order_items =
        bookingSummary.order.order_items.filter(
          _item => _item.reference_id !== item.system_service_id
        );

      executeCalculations({
        isDiscountApplied: discountApplied.value,
        couponId: coupon?.value?.coupon_id,
        editable: editable.value,
        bookingSummary,
        couponDiscount: originalCouponDiscount.value,
        bookingOrigin: bookingOrigin.value,
        isRequestBookingUpdateButtonDisabled
      });
    };

    const discountRequested = () => {
      if (!discountApplied.value) {
        // If user applies for a discount
        acceptDiscount.value = true;
        root.$scrollTo('#discount');
      } else {
        discountSelected();
      }
    };

    const discountSelected = () => {
      if (!bookingSummary.slot_start || !bookingSummary.slot_end) {
        // slots must be selected to request a discount
        state.error.text = globalThis.$i18n.t(
          'customer.space.book_preview.booking_slots_error'
        ) as string;
        state.error.type = 'calendar';
        root.$scrollTo('#calendar', 1500, {
          offset: -60
        });
        return;
      }

      // Toggle discount applied boolean
      discountApplied.value = !discountApplied.value;
      acceptDiscount.value = false;
      bookingSummary.is_discount_applied = discountApplied.value;
      bookingSummary.discount_rate = props.space.discount_percentage || null;

      executeCalculations({
        isDiscountApplied: discountApplied.value,
        couponId: coupon?.value?.coupon_id,
        editable: editable.value,
        bookingSummary,
        couponDiscount: originalCouponDiscount.value,
        bookingOrigin: bookingOrigin.value,
        isRequestBookingUpdateButtonDisabled
      });
    };

    const removeService = item => {
      EventBus.$emit('removeService', item);
      onRemoveEvent(item.service_type.toLowerCase(), {
        ...item,
        system_service_id: item.reference_id
      });
    };

    /**
     * Send event to SpacePageWrapper to open images carousel
     * @param imageIndex - the image that needs to be opened as main image
     */
    const onShowImages = (imageIndex: number): void => {
      emit('onShowImages', imageIndex);
    };

    const handleCouponAction = (appliedCoupon: Maybe<CouponType>) => {
      coupon.value = appliedCoupon ? appliedCoupon : null;
      bookingSummary.is_coupon_applied = !!appliedCoupon;
      bookingSummary.discount_rate = coupon?.value?.discount_percentage || null;

      if (calculationInput.input.booking_start)
        executeCalculations({
          isDiscountApplied: discountApplied.value,
          couponId: coupon?.value?.coupon_id,
          editable: editable.value,
          bookingSummary,
          couponDiscount: originalCouponDiscount.value,
          bookingOrigin: bookingOrigin.value,
          isRequestBookingUpdateButtonDisabled
        });
    };

    const backToOriginal = async () => {
      globalThis.$router.back();
    };

    const onSpaceTagsVisible = (isVisible: boolean): void => {
      if (isVisible) {
        spaceTagsVisible.value = true;
      }
    };

    const seoUpdatesInProgress = ref<boolean>(false);
    const isSpaceInfoUpdated = ref<boolean>(false);
    const seoSpaceH1 = ref<Nullable<HTMLElement>>(null);
    const seoSpaceH2 = ref<string>('');
    const seoSpaceDescription = ref<string>('');

    const {
      mutate: changeSeoInfo
    }: UseMutationReturn<
      UpdateSpaceSeoDetailsMutation,
      UpdateSpaceSeoDetailsMutationVariables
    > = useUpdateSpaceSeoDetailsMutation();

    const onRevertChanges = (): void => {
      seoSpaceH1.value.innerHTML = props.spaceSeoDetails.h1;
      EventBus.$emit('revertAdminUpdates');
      seoUpdatesInProgress.value = false;
    };

    const handleAdminUpdates = (element: string, updates: string): void => {
      if (element === 'seoSpaceH2') {
        seoSpaceH2.value = updates;
      } else {
        seoSpaceDescription.value = updates;
      }
      handleAdminInput();
    };
    const handleAdminInput = (): void => {
      seoUpdatesInProgress.value = true;
    };
    /**
     * Handles partial rich text formatting (bold and italic text)
     * @param event
     */
    const handleKeyDown = (event: any): void => {
      if (event.ctrlKey || event.metaKey) {
        switch (event.key.toLowerCase()) {
          case 'b':
            event.preventDefault();
            document.execCommand('bold');
            break;
          case 'i':
            event.preventDefault();
            document.execCommand('italic');
            break;
        }
      }
    };
    const hasChanges = (): boolean => {
      return seoUpdatesInProgress.value;
    };

    const onClose = (): void => {
      isSpaceInfoUpdated.value = false;
    };

    const onSaveChanges = (): void => {
      const input: SpaceSeoDetails = {
        space_id: props.space.space_id,
        h1: seoSpaceH1.value?.innerHTML || props.spaceSeoDetails.h1,
        h2: seoSpaceH2.value || props.spaceSeoDetails.h2,
        description:
          seoSpaceDescription.value || props.spaceSeoDetails.description,
        locale: globalThis.$i18n.locale.toUpperCase()
      };
      changeSeoInfo({ input })
        .then(() => {
          emit('refetchSeoDetails');
          seoUpdatesInProgress.value = false;
          isSpaceInfoUpdated.value = true;
        })
        .catch(({ graphQLErrors }) => {
          if (graphQLErrors) {
            console.log(graphQLErrors);
          }
        });
    };
    const isSaved = (): boolean => {
      return isSpaceInfoUpdated.value;
    };

    const scrollShadow = reactive({
      top: false,
      bottom: false
    });
    const onSummaryScroll = (e: any) => {
      scrollShadow.bottom =
        e.target.scrollHeight - e.target.scrollTop - e.target.offsetHeight > 1;
      scrollShadow.top = e.target.scrollTop !== 0;
    };

    return {
      acceptDiscount,
      availability,
      bookingSummary,
      coupon,
      discountApplied,
      editable,
      forceApplyCoupon,
      hasSlotsBeenSelected,
      hasUnfinishedAction,
      isRequestBookingUpdateButtonDisabled,
      modalSocialStatus,
      reservationsLimit,
      scrollShadow,
      selectedSlots,
      seoSpaceH1,
      seoSpaceH2,
      seoSpaceDescription,
      showMap,
      spaceCategories,
      spaceConfigurations,
      spaceFacilitiesComponent,
      spaceFeatures,
      spaceServiceBalance: computed(
        () => services.value?.space_service_balance || []
      ),
      spaceServices,
      spaceTagsVisible,
      state,
      venueServices,
      unfinishedActionType,
      user,
      ChatMessageType,
      SpaceBookingType,
      UserRoleState,
      backToOriginal,
      cancelPreSaveSpaceAction,
      checkRequiredBookingFields,
      continuePreSaveAction,
      copyLink,
      createChat,
      discountRequested,
      discountSelected,
      isSaved,
      hasChanges,
      handleAdminInput,
      handleAdminUpdates,
      handleCouponAction,
      handleKeyDown,
      handleSubmit,
      onClose,
      onCountChanged,
      onSaveChanges,
      onMapShow,
      onRemoveEvent,
      onRevertChanges,
      onShowImages,
      onSpaceTagsVisible,
      onSummaryScroll,
      onUpdateEvent,
      removeService,
      updateConfiguration
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.customer-space-page {
  @include mixins.flex-column-stretch-start;
  min-height: calc(100vh - 62px);
  max-width: 1280px;
  margin: 0 auto;

  .space-title {
    margin: 40px 0 0;
    @media #{var.$medium} {
      margin: 20px 0;
    }
    @media #{var.$small} {
      margin: -20px 0 40px;
    }
    @media #{var.$small-s} {
      margin: 0 0 40px;
    }
  }

  .space-inactive {
    text-align: center;
    margin-bottom: 40px;
    font-size: 30px;
    color: var.$red-1;
  }

  @media #{var.$small} {
    margin-top: 100px;
  }

  .main-content {
    @include mixins.flex-start-between;

    &-left {
      width: 60%;
      .organisation-rating {
        padding-left: 10px;
        @media #{var.$small} {
          margin-bottom: 24px;
        }
        .rating-title {
          margin-bottom: 16px;
        }
        .organisation-details-rating-info {
          justify-content: flex-start;
        }
      }
      .space-social-info {
        margin-bottom: 24px;
        @include mixins.font-16px-22lh-Regular;
        &-link {
          color: var.$blue-1;
          cursor: pointer;
          white-space: nowrap;
        }
        i {
          color: var.$blue-1;
        }
      }
      .expected-guests-plate {
        display: flex;
        flex-direction: column;
        margin-bottom: 32px;

        &-title {
          @include mixins.flex-center;
          margin: 0 0 20px;
          border: none;
          width: 100%;

          @include mixins.font-16px-22lh-Regular;
          color: var.$dark-3;

          @media #{var.$small-s} {
            justify-content: center;
          }
        }
        &-content {
          @include mixins.font-18px-24lh-Regular;
          width: 100%;
          display: flex;
          justify-content: space-between;
          align-items: center;
          padding: 12px 0;
          border-bottom: var.$border-1-dark-4;

          .content-left {
            .content-title {
              &-icon {
                margin: 0 11px 0 2px;
              }
            }
            .content-label {
              @include mixins.font-14px-20lh-Regular;
              color: var.$dark-3;
              margin-top: 8px;
            }
          }
          .increment-input {
            align-self: flex-end;
          }
        }
        .error {
          padding: 20px 0 0;
        }
      }
      .space-page__seo {
        &-title {
          margin: 28px 0 20px;
          text-align: center;
        }
        &-text {
          @include mixins.font-16px-22lh-Regular;
          text-align: center;
          margin-bottom: 40px;
        }
      }
    }

    &-right {
      position: sticky;
      top: 80px;
      min-width: 375px;
      margin-left: 20px;
      z-index: 1;
      display: flex;
      flex-direction: column;
      height: calc(100vh - 94px);
      overflow: hidden;
    }

    @media #{var.$small} {
      &-left {
        width: 100%;
        overflow-x: clip;
      }
      &-right {
        display: none;
      }
      &.mobile-booking {
        .main-content-right {
          min-width: unset;
          width: 100%;
          height: 100%;
          display: block;
          position: fixed;
          top: 0;
          z-index: 12;
          left: 0;
          margin: 0;
          background-color: rgba(var.$dark-1, 0.65);
          background-color: var.$white;
        }
      }
    }
  }

  &,
  & * {
    box-sizing: border-box;
  }

  .booking-preview {
    position: relative;
    width: 100%;
    margin-top: 15px;
    display: flex;
    flex-direction: column;
    justify-content: space-between;
    border: var.$border-1-dark-4;
    border-radius: 4px;
    max-width: 450px;
    overflow: hidden;

    &-wrapper {
      padding: 0 24px 10px;
      height: 100%;
      overflow-y: scroll;
    }

    .summary-footer {
      position: relative;
      z-index: 3;
      padding: 0 20px 20px;
    }
    .scroll-shadow {
      box-shadow: 0 -6px 18px -2px rgba(#000000, 0.2);
      transition: box-shadow 0.3s linear;
    }
    .booking-preview-top {
      padding: 20px 20px 0;
    }
    .shadow-top {
      position: relative;
      z-index: 3;
      width: 100%;
      box-shadow: 0 6px 18px -2px rgba(#000000, 0.2);
      transition: box-shadow 0.3s linear;
    }

    &__heading {
      display: flex;
      align-items: center;
      justify-content: space-between;
      position: fixed;
      top: 0;
      left: 0;
      width: 100%;
      box-sizing: border-box;
      background-color: var.$white;
      z-index: 2;
    }

    &__close {
      font-size: 20px;
      color: var.$dark-3;
    }

    &-header {
      display: none;
    }

    .book-now-button {
      position: relative;
      margin-top: 10px;
      width: 100%;

      &-label {
        margin-left: 5px;
      }
    }
    .action-button {
      position: relative;
      margin-top: 10px;
      width: 100%;
    }

    @media #{var.$small} {
      margin-top: 0;
      padding: 66px 0 20px;
      max-width: unset;
      height: 100%;
      border-radius: 0;
      &-header {
        @include mixins.flex-start-between;
        @include mixins.font-20px-24lh-Bold;
        margin-bottom: 20px;
      }
      &__heading {
        padding: 10px 40px 20px 60px;
      }
    }

    @media (max-width: 540px) {
      ::-webkit-scrollbar {
        width: 10px;
      }
      ::-webkit-scrollbar-thumb {
        border: 4px solid rgba(0, 0, 0, 0);
        background-clip: padding-box;
        border-radius: 20px;
        background-color: var.$dark-4;
      }
      &-wrapper {
        padding: 0 20px 0 0;
      }
      &__heading {
        padding: 10px 20px 20px;
      }
    }

    .discount-rules {
      margin-top: 15px;

      &__description {
        width: 100%;
        text-align: center;
        @include mixins.font-16px-22lh-Medium;
      }

      &__actions {
        display: flex;
        justify-content: space-between;
        margin: 15px 0;
        .ui-button {
          width: 162px;
          @media #{var.$small-s} {
            width: unset;
          }
        }
      }
    }
  }

  .error {
    padding: 20px 0;
    color: var.$red-1;
    width: 100%;
    text-align: center;
  }
}
.images-wrapper {
  position: fixed;
  top: 0;
  left: 0;
  width: 100%;
  height: 100%;
  background-color: rgba(var.$dark-1, 0.85);
  z-index: 10;
  padding: 0 5vw;
}
</style>
