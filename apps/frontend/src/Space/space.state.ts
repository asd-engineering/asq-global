import { reactive, Ref } from '@vue/composition-api';
import {
  ISpacePageState,
  ISpacePageQueryParams,
  ParsedServiceType,
  IBookingSummary
} from '@/Space/space.types';
import { dateFormat } from '@/util/dates';
import qs, { ParsedQuery } from 'query-string';
import { getStorageToken } from '@/Authentication/utils/storage';
import { VenueService } from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';

export class SpacePageState {
  public state: ISpacePageState;

  constructor() {
    this.state = reactive({
      isMobileBookingPanel: false,
      showUnpaidReservationModal: false,
      showBookingConfirmationModal: false,
      error: {
        text: '',
        type: ''
      }
    });
  }
}

export class BookingSummaryState {
  public summary: IBookingSummary;

  constructor() {
    this.summary = reactive({
      space: {},
      attendees_max: 0,
      attendees_selected_count: 0,
      slot_start: 0,
      slot_end: 0,
      is_discount_applied: false,
      is_coupon_applied: false,
      discount_rate: null,
      order: {
        discount_total: null,
        order_items: [],
        order_total: null,
        order_total_vat_excl: null
      },
      vat_21: null,
      vat_9: null,
      total_vat_excl: null,
      total: null
    });
  }

  /**
   * @description
   * Get cached booking summary from local storage.
   * Set booking summary to reactive summary object if cache found.
   * @param spaceId
   * @param discountApplied
   */
  getCachedSummary(
    spaceId: number,
    discountApplied: Ref<boolean>
  ): Nullable<IBookingSummary> {
    if (process.browser) {
      if (getStorageToken()) {
        const bookingFromStorage: Nullable<string> = localStorage.getItem(
          'cachedBookingSummary'
        );
        const booking = bookingFromStorage
          ? JSON.parse(bookingFromStorage)
          : undefined;

        if (booking && spaceId === booking?.space.space_id) {
          Object.assign(this.summary, booking);
          discountApplied.value = booking.is_discount_applied;
          localStorage.removeItem('cachedBookingSummary');
          return this.summary;
        }
        return null;
      } else {
        localStorage.removeItem('cachedBookingSummary');
      }
    }
    return null;
  }
}

export class SpacePageQueryParams {
  public params: ISpacePageQueryParams;

  constructor() {
    this.params = reactive({
      slotStart: null,
      slotEnd: null,
      configuration: null,
      isDiscountRequested: false,
      facilities: [],
      caterings: [],
      couponDiscount: null,
      couponId: null,
      attendees: null,
      editable: false
    });
  }

  /**
   * @description
   * Read query params from url and set them to reactive params object.
   */
  readQuery(): void {
    const currentQueryParams: ParsedQuery = qs.parse(location.search, {
      arrayFormat: 'bracket'
    });

    for (const key in currentQueryParams) {
      if (
        Object.prototype.hasOwnProperty.call(currentQueryParams, key) &&
        key in this.params
      ) {
        if (['facilities', 'caterings'].includes(key)) {
          const services: ParsedServiceType[] = [];
          for (const service of currentQueryParams[key]) {
            const [
              service_name,
              referenceId,
              quantity,
              is_mandatory,
              system_service_id
            ]: string[] = service.split('+');
            services.push({
              service_name,
              referenceId: parseInt(referenceId),
              quantity: parseInt(quantity),
              is_mandatory: JSON.parse(is_mandatory),
              system_service_id: parseInt(system_service_id)
            });
          }
          this.params[key] = services;
        } else {
          this.params[key] = JSON.parse(currentQueryParams[key]);
        }
      }
    }
  }
}

export class StaticVenueServices {
  public services: {
    facilities: VenueService[];
    catering: VenueService[];
  };

  constructor() {
    this.services = reactive({
      facilities: [] as VenueService[],
      catering: [] as VenueService[]
    });
  }
}

export class AvailableVenueServices {
  public services: {
    facilities: VenueService[];
    catering: VenueService[];
    updated: boolean;
  };

  constructor() {
    this.services = reactive({
      facilities: [] as VenueService[],
      catering: [] as VenueService[],
      updated: false
    });
  }
}

export class AvailableSpaceServices {
  public services: {
    default: VenueService[];
    onDemand: VenueService[];
    updated: boolean;
  };

  constructor() {
    this.services = reactive({
      default: [] as VenueService[],
      onDemand: [] as VenueService[],
      updated: false
    });
  }
}
