export interface DataTableCSS {
  table: string;
  theadTh: string;
  thWrapper: string;
  arrowsWrapper: string;
  arrowUp: string;
  arrowDown: string;
  footer: string;
}

export interface DataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: string;
  sortField: string;
}

export interface PayoutDataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: string;
  sortField: string;
}

export interface CouponDataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: string;
  sortField: string;
}

export interface FeedbackDataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: string;
  sortField: string;
}

export interface CityDataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: 'asc' | 'desc';
  sortField: string;
}

export interface SpaceDataTableSettings {
  datatableCSS: DataTableCSS;
  isLoading: boolean;
  sort: 'asc' | 'desc';
  sortField: string;
}

export const DATA_TABLE_SETTINGS: DataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'firstName'
};

export const CITY_DATA_TABLE_SETTINGS: CityDataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'cityName'
};

export const SPACE_DATA_TABLE_SETTINGS: SpaceDataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'spaceName'
};

export const FEEDBACK_DATA_TABLE_SETTINGS: FeedbackDataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'feedbackOrder'
};

export const PAYOUT_DATA_TABLE_SETTINGS: PayoutDataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'bookingId'
};

export const COUPON_DATA_TABLE_SETTINGS: CouponDataTableSettings = {
  datatableCSS: {
    table: 'table table-hover table-center',
    theadTh: 'header-item',
    thWrapper: 'th-wrapper',
    arrowsWrapper: 'arrows-wrapper',
    arrowUp: 'arrow up',
    arrowDown: 'arrow down',
    footer: 'footer'
  },
  isLoading: false,
  sort: 'asc',
  sortField: 'couponCode'
};
