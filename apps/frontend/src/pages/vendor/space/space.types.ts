export type ActivityType = {
  value: boolean;
  id: number;
  category_name: string;
};

export interface ActivitiesObjectType {
  [key: string]: ActivityType;
}

export type CategoryType = {
  category_id: number;
  category_json: {};
  category_name: string;
  category_description: string;
};
