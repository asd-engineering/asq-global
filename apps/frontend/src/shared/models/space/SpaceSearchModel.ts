import BaseModel from '@/shared/models/BaseModel';
import { Nullable } from '@/typings/global';

class SpaceSearchModel extends BaseModel {
  activities: any[];
  favorite: boolean;
  halfDayPrice: Nullable<number>;
  id: string;
  name: string;
  images: any[];
  spaceUrl: string;
  spaceSize: Nullable<number>;
  venueId: string;
  venueUrl: string;

  constructor({ venueId, venueUrl }) {
    super();
    this.id = '';
    this.venueId = venueId;
    this.name = '';
    this.images = [];
    this.activities = [];
    this.favorite = false;
    this.halfDayPrice = null;
    this.spaceUrl = '';
    this.venueUrl = venueUrl;
    this.spaceSize = null;
  }

  apiAttributes(slugFlag): Record<string, string> {
    return !slugFlag
      ? {
          id: 'space_id',
          name: 'space_name',
          images: 'images',
          activities: 'activities',
          favorite: 'favorite',
          halfDayPrice: 'half_day_price',
          spaceUrl: 'space_url',
          spaceSize: 'space_size'
        }
      : {
          id: 'space_id',
          name: 'space_name',
          images: 'space_images',
          activities: 'space_categories',
          favorite: 'favorite',
          halfDayPrice: 'half_day_price',
          spaceUrl: 'space_url',
          spaceSize: 'space_size'
        };
  }

  loadFromAPI({ model, slugFlag }: { model: any; slugFlag: boolean }): void {
    Object.keys(this.apiAttributes(slugFlag)).forEach((key: string): void => {
      this[key] = model[this.apiAttributes(slugFlag)[key]]
        ? model[this.apiAttributes(slugFlag)[key]]
        : this[key];
    });
  }

  mapActivities({
    space,
    activitiesList,
    findByProp
  }: {
    space: any;
    activitiesList: any[];
    findByProp: string;
  }): void {
    this.activities = space.activities.map(
      (act: string): { id: number; title: string } => {
        const existedActivity = activitiesList.find(
          (item: any): boolean => item[findByProp] === act
        );

        return {
          id: existedActivity.category_id,
          title: existedActivity.category_name
        };
      }
    );
  }
}

export default SpaceSearchModel;
