import BaseModel from '@/shared/models/BaseModel';
import SpaceSearchModel from '@/shared/models/space/SpaceSearchModel';
import { Nullable } from '@/typings/global';

class VenueSearchModel extends BaseModel {
  id: string;
  images: Nullable<any[]>;
  lat: string;
  lng: string;
  name: string;
  startingPrice: number;
  venueUrl: Nullable<string>;
  workingTime: any[];

  constructor() {
    super();
    this.id = '';
    this.name = '';
    this.images = null;
    this.lat = '';
    this.lng = '';
    this.startingPrice = 0;
    this.workingTime = [];
    this.venueUrl = null;
  }

  apiAttributes(): Record<string, string> {
    return {
      id: 'venue_id',
      name: 'venue_name',
      images: 'images',
      lat: 'latitude',
      lng: 'longitude',
      startingPrice: 'starting_price',
      workingTime: 'working_time',
      venueUrl: 'venue_url'
    };
  }

  setSpaces({
    venue,
    venueId,
    activitiesList,
    venueUrl
  }: {
    venue: any;
    venueId: string;
    activitiesList: any[];
    venueUrl: string;
  }): void {
    this.spaces = venue.spaces.map((el: any) => {
      const space: SpaceSearchModel = new SpaceSearchModel({
        venueId,
        venueUrl
      });
      space.loadFromAPI({ model: el, slugFlag: false });
      space.mapActivities({ space, activitiesList, findByProp: 'category_id' });
      return space;
    });
  }

  get location(): { lat: number; lng: number } {
    return {
      lat: this.lat,
      lng: this.lng
    };
  }

  get price(): number {
    return this.startingPrice;
  }
}

export default VenueSearchModel;
