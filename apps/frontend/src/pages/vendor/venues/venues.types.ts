import { Nullable } from '@/typings/global';

type ImageType = {
  entity_id: number;
  entity_type: string;
  image_id: number;
  order: number;
  image_url: Nullable<string>;
};

type VenueWorkingTimeType = {
  close_time: number;
  open_time: number;
  week_day: number;
};

export type VenueType = {
  address: string;
  allow_customer_catering: boolean;
  contact_email: string;
  contact_name: string;
  contact_phone: string;
  geo_id: number;
  host_avatar_link: string;
  images: ImageType[];
  is_active: boolean;
  min_price: Nullable<number>;
  organisation_id: number;
  organisation_name: string;
  place_id: string;
  spaces: {};
  spaces_count: number;
  status: string;
  venue_description: string;
  venue_rules?: string;
  venue_id: number;
  venue_images: string[];
  venue_meta_description: Nullable<string>;
  venue_meta_title: Nullable<string>;
  venue_name: string;
  venue_slug: string;
  venue_url: string;
  working_time: VenueWorkingTimeType[];
};
