import {
  ConfigurationType,
  OrderItemType,
  Space,
  SpaceService,
  SystemServiceType,
  VenueService
} from '@/generated-types/graphql.types';
import { Nullable } from '@/typings/global';
import { PageFAQQuestion } from '@/components/component.types';

export interface IOrderItem {
  reference_id: number;
  order_item_type: OrderItemType;
  quantity: number;
  price?: Nullable<number>;
  name?: string;
  configuration_type?: Nullable<ConfigurationType>;
  service_type?: Nullable<SystemServiceType>;
  system_service_id?: Nullable<number>;
  is_mandatory?: Nullable<boolean>;
}

export interface ICalculationInput {
  input: {
    booking_start: Nullable<string>;
    booking_end: Nullable<string>;
    is_discount_requested: boolean;
    order_items: IOrderItem[];
    coupon_id?: Nullable<number>;
    booking_edit_mode?: Record<string, number> | null;
  };
}

interface IOrder {
  discount_total: Nullable<number>;
  order_items: IOrderItem[];
  order_total: Nullable<number>;
  order_total_vat_excl: Nullable<number>;
}
export interface IBookingSummary {
  space: Space | {};
  attendees_max: number;
  attendees_selected_count: number;
  slot_start: number;
  slot_end: number;
  is_discount_applied: boolean;
  is_coupon_applied: boolean;
  discount_rate: Nullable<number>;
  order: IOrder;
  vat_21: Nullable<number>;
  vat_9: Nullable<number>;
  total_vat_excl: Nullable<number>;
  total: Nullable<number>;
}

export interface ISpacePageState {
  isMobileBookingPanel: boolean;
  showUnpaidReservationModal: boolean;
  showBookingConfirmationModal: boolean;
  error: {
    text: string;
    type: string;
  };
}

export type ParsedServiceType = {
  service_name: string;
  referenceId: number;
  quantity: number;
  is_mandatory: boolean;
  system_service_id: number;
};

export interface ISpacePageQueryParams {
  slotStart: Nullable<number>;
  slotEnd: Nullable<number>;
  configuration: Nullable<number>;
  isDiscountRequested: boolean;
  facilities: ParsedServiceType[];
  caterings: ParsedServiceType[];
  couponDiscount: Nullable<number>;
  couponId: Nullable<number>;
  attendees: Nullable<number>;
  editable: boolean;
}

export type ExtendedVenueService = VenueService & {
  selected: number;
  remaining_inventory: number | null;
};

export type ExtendedSpaceService = SpaceService & {
  remaining_inventory: number | null;
};

export type SpaceSeoDataType = {
  h1: string;
  h2?: string;
  description?: string;
  metaTitle: string;
  metaDescription: string;
  faqQuestions: PageFAQQuestion[];
  extraSeo: { title: string; description: string }[];
};
