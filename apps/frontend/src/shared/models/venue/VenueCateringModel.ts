import BaseForm from '@/shared/models/BaseForm';

class VenueCateringModel extends BaseForm {
  cateringItems: any[];
  id: string;
  ownCatering: boolean;

  constructor() {
    super();
    this.id = '';
    this.ownCatering = true;
    this.cateringItems = [];
  }

  apiAttributes(): Record<string, string> {
    return {
      id: 'id',
      cateringItems: 'catering-items'
    };
  }
}

export default VenueCateringModel;
