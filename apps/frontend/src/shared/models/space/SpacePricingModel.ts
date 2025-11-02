import BaseForm from '@/shared/models/BaseForm';
import { Nullable } from '@/typings/global';

class SpaceBookingRulesModel extends BaseForm {
  day_price: Nullable<number>;
  discount_description: string;
  discount_percentage: number;
  full_day_price: Nullable<number>;
  half_day_price: Nullable<number>;
  has_discount: boolean;
  id: string;
  service_break: number;
  short_day_price: Nullable<number>;

  constructor() {
    super();
    this.id = '';
    this.half_day_price = null;
    this.day_price = null;
    this.full_day_price = null;
    this.short_day_price = null;
    this.service_break = 0;
    this.discount_percentage = 0;
    this.discount_description = '';
    this.has_discount = false;
  }
}

export default SpaceBookingRulesModel;
