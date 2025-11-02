import VenueCateringModel from '@/shared/models/venue/VenueCateringModel';

class VenueCateringForm extends VenueCateringModel {
  hideAttributes(): string[] {
    return ['id'];
  }
}

export default VenueCateringForm;
