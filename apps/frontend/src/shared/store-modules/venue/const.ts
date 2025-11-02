export interface Filter {
  searchKey: string;
  address: string[];
  isDirectBooking: boolean;
  features: {
    wheelchair_accessible: boolean;
    public_transport_nearby: boolean;
    rooms_for_overnight_stay: boolean;
    inspiring_location: boolean;
    waterside: boolean;
    garden_terrace_or_courtyard: boolean;
    catering: boolean;
    bar_cafe: boolean;
    restaurant: boolean;
    host_on_site: boolean;
    privacy: boolean;
    air_conditioning: boolean;
    cabled_internet: boolean;
    toilet_for_disabled: boolean;
  };
  facilities: {
    self_service_coffee: boolean;
    smart_board: boolean;
    white_board: boolean;
    flipover: boolean;
    flat_tv: boolean;
    video_conferencing: boolean;
    audio_conferencing: boolean;
    beamer: boolean;
    light_installation: boolean;
    scanner: boolean;
    printer: boolean;
    copier: boolean;
    sound_system_incl_mic: boolean;
    sound_system_excl_mic: boolean;
    stage_parts: boolean;
    parking: boolean;
    lockers: boolean;
    kitchen: boolean;
  };
  activities: {
    we_meet: boolean;
    we_present: boolean;
    we_train: boolean;
    we_celebrate: boolean;
  };
  more: {
    attendees: number;
    configurations: {
      block_boardroom: boolean;
      u_shape: boolean;
      theatre: boolean;
      classroom: boolean;
      circle: boolean;
      open_space: boolean;
      cocktail: boolean;
      informal: boolean;
      banquet: boolean;
    };
  };
  price: {
    prices: number[];
    counts: number[];
    value: [number, number];
  };
  time: {
    day: null | string;
    mode: {
      all_day: boolean;
      morning: boolean;
      afternoon: boolean;
      evening: boolean;
      custom_time: boolean;
    };
    from: null | string;
    to: null | string;
  };
}

export const defaultFilter: Filter = {
  searchKey: '',
  address: [],
  isDirectBooking: false,
  features: {
    wheelchair_accessible: false,
    public_transport_nearby: false,
    rooms_for_overnight_stay: false,
    inspiring_location: false,
    waterside: false,
    garden_terrace_or_courtyard: false,
    catering: false,
    bar_cafe: false,
    restaurant: false,
    host_on_site: false,
    privacy: false,
    air_conditioning: false,
    cabled_internet: false,
    toilet_for_disabled: false
  },
  facilities: {
    self_service_coffee: false,
    smart_board: false,
    white_board: false,
    flipover: false,
    flat_tv: false,
    video_conferencing: false,
    audio_conferencing: false,
    beamer: false,
    light_installation: false,
    scanner: false,
    printer: false,
    copier: false,
    sound_system_incl_mic: false,
    sound_system_excl_mic: false,
    stage_parts: false,
    parking: false,
    lockers: false,
    kitchen: false
  },
  activities: {
    we_meet: false,
    we_present: false,
    we_train: false,
    we_celebrate: false
  },
  more: {
    attendees: 15,
    configurations: {
      block_boardroom: false,
      u_shape: false,
      theatre: false,
      classroom: false,
      circle: false,
      open_space: false,
      cocktail: false,
      informal: false,
      banquet: false
    }
  },
  price: {
    prices: [],
    counts: [],
    value: [0, 0]
  },
  time: {
    day: null,
    mode: {
      all_day: true,
      morning: false,
      afternoon: false,
      evening: false,
      custom_time: false
    },
    from: null,
    to: null
  }
};

export const defaultImages: string[] = [
  'https://media.asq.global/gallery/assets/common/hero-1_usAaYpuio.png',
  'https://media.asq.global/gallery/assets/common/hero-2_J4-_qbDnS.png',
  'https://media.asq.global/gallery/assets/common/hero-3_kjdVpmdc7.png',
  'https://media.asq.global/gallery/assets/common/space-1_2nBbJTkON.png',
  'https://media.asq.global/gallery/assets/common/space-2_91aDthl5r.png'
];

export const venueFeatureKeys: string[] = [
  'wheelchair_accessible',
  'public_transport_nearby',
  'rooms_for_overnight_stay',
  'inspiring_location',
  'waterside',
  'garden_terrace_or_courtyard',
  'catering',
  'bar_cafe',
  'restaurant',
  'host_on_site'
];

export const spaceFeatureKeys: string[] = [
  'privacy',
  'waterside',
  'air_conditioning',
  'cabled_internet',
  'toilet_for_the_disabled'
];
