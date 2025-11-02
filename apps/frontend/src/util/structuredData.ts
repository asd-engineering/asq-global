import { Undefined, Nullable } from '@/typings/global';

type GeoCoordinatesType = {
  '@type': String;
  latitude: Number;
  longitude: Number;
};

type AddressLocalityType = {
  seo_entity_name: String;
  seo_entity_slug: String;
  __typename: String;
};

type AddressType = {
  '@type': String;
  streetAddress: String;
  addressLocality: AddressLocalityType;
  addressRegion: AddressLocalityType;
  postalCode: String;
};

type OpeningHoursSpecificationType = {
  '@type': String;
  dayOfWeek: String;
  opens: String;
  closes: String;
};

export type SpaceStructuredDataType = {
  '@context': string;
  '@type': string[];
  name: string;
  description: string;
  image: string[];
  geo?: GeoCoordinatesType;
  address?: AddressType;
  url: Undefined<Nullable<string>>;
  branchCode?: Nullable<number>;
  openingHoursSpecification?: OpeningHoursSpecificationType[];
  gtin13?: Nullable<string>;
};

export type VenueStructuredDataType = {
  '@context': string;
  '@type': string[];
  name: string;
  description: string;
  photo: string;
  image: string[];
  geo?: GeoCoordinatesType;
  address?: AddressType;
  url: Undefined<Nullable<string>>;
  email: string;
  telephone: string;
  branchCode: string;
  openingHoursSpecification?: OpeningHoursSpecificationType[];
};

export type ArticleStructuredDataType = {
  '@context': string;
  '@type': string;
  image: [Undefined<Nullable<string>>];
  headline: Undefined<string>;
  datePublished: Undefined<string>;
  dateModified: Undefined<GeoCoordinatesType> | string;
  author: [
    {
      '@type': string;
      name: Undefined<string>;
    }
  ];
};
