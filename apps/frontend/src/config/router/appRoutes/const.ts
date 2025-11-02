export const ROUTE_LIST_NAMES: {
  MAIN: string;
  SPACES: string;
  VENDOR_BOOKINGS: string;
  VENUE_SETTINGS: {
    MAIN: string;
    DETAILS: string;
    FACILITIES: string;
    CATERING: string;
    TAGS: string;
  };
  SPACE_SETTINGS: {
    MAIN: string;
    DETAILS: string;
    CONFIGURATIONS: string;
    BOOKING_RULES: string;
    FACILITIES: string;
    PRICING: string;
    FEATURES: string;
  };
  CREATE_SPACE: {
    MAIN: string;
    DETAILS: string;
    CONFIGURATIONS: string;
    BOOKING_RULES: string;
    FACILITIES: string;
    PRICING: string;
    FEATURES: string;
  };
  ONBOARDING: {
    MAIN: string;
    ORGANISATION_DETAILS: string;
    VENUE: {
      MAIN: string;
      DETAILS: string;
      FACILITIES: string;
      CATERING: string;
      TAGS: string;
    };
    SPACE: {
      MAIN: string;
      DETAILS: string;
      CONFIGURATIONS: string;
      BOOKING_RULES: string;
      FACILITIES: string;
      PRICING: string;
      FEATURES: string;
    };
  };
  PROFILE: {
    MAIN: string;
    ACCOUNT: string;
    NOTIFICATIONS: string;
    FINANCE: string;
    PAYOUT: string;
    HISTORY: string;
    ORGANISATION: string;
    TEAM: string;
    SOCIAL: string;
  };
  ERRORS: {
    NOT_FOUND: string;
    SERVER_ERROR: string;
  };
  SUCCESS: {
    VENUE_CREATED: string;
    SPACE_CREATED: string;
  };
  CUSTOMERS: string;
  CUSTOMERS_SEARCH: {
    MAIN: string;
    DETAIL: string;
  };
  CUSTOMER: {
    MAIN: string;
    VENUE: {
      MAIN: string;
    };
  };
} = {
  MAIN: 'main',
  SPACES: 'spaces',
  VENDOR_BOOKINGS: 'vendor-bookings',
  VENUE_SETTINGS: {
    MAIN: 'venue-settings',
    DETAILS: 'venue-settings-details',
    FACILITIES: 'venue-settings-facilities',
    CATERING: 'venue-settings-catering',
    TAGS: 'venue-settings-tags'
  },
  SPACE_SETTINGS: {
    MAIN: 'space-settings',
    DETAILS: 'space-settings-details',
    CONFIGURATIONS: 'space-settings-configurations',
    BOOKING_RULES: 'space-settings-booking-rules',
    FACILITIES: 'space-settings-facilities',
    PRICING: 'space-settings-pricing',
    FEATURES: 'space-settings-features'
  },
  CREATE_SPACE: {
    MAIN: 'create-space',
    DETAILS: 'create-space-details',
    CONFIGURATIONS: 'create-space-configurations',
    BOOKING_RULES: 'create-space-booking-rules',
    FACILITIES: 'create-space-facilities',
    PRICING: 'create-space-pricing',
    FEATURES: 'create-space-features'
  },
  ONBOARDING: {
    MAIN: 'onboarding',
    ORGANISATION_DETAILS: 'onboarding-organisation-details',
    VENUE: {
      MAIN: 'venue-onboarding',
      DETAILS: 'venue-onboarding-details',
      FACILITIES: 'venue-onboarding-facilities',
      CATERING: 'venue-onboarding-catering',
      TAGS: 'venue-onboarding-tags'
    },
    SPACE: {
      MAIN: 'space-onboarding',
      DETAILS: 'space-details-onboarding',
      CONFIGURATIONS: 'space-configurations-onboarding',
      BOOKING_RULES: 'space-booking-rules-onboarding',
      FACILITIES: 'space-facilities-onboarding',
      PRICING: 'space-pricing-onboarding',
      FEATURES: 'space-features-onboarding'
    }
  },
  PROFILE: {
    MAIN: 'profile',
    ACCOUNT: 'profile-account',
    FINANCE: 'profile-finance',
    PAYOUT: 'profile-finance-payout',
    HISTORY: 'profile-finance-history',
    ORGANISATION: 'profile-organisation',
    TEAM: 'profile-team',
    SOCIAL: 'profile-social'
  },
  ERRORS: {
    NOT_FOUND: 'not-found',
    SERVER_ERROR: 'server-error'
  },
  SUCCESS: {
    VENUE_CREATED: 'venue-success',
    SPACE_CREATED: 'space-success'
  },
  BOOKINGS: {
    VENDOR: 'bookings-vendor'
  },
  CUSTOMERS: 'customers',
  CUSTOMERS_SEARCH: {
    MAIN: 'customers-search-main',
    DETAIL: 'customers-search-detail'
  },
  CUSTOMER: {
    MAIN: 'customer',
    VENUE: {
      MAIN: 'customer-venue'
    }
  }
};

export const PUBLIC_ROUTES: string[] = [
  'main',
  'customers-search-main',
  'customers-search-detail',
  'customer',
  'customer-venue',
  'customer-space'
];
