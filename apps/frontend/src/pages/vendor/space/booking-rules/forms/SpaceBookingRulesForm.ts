import SpaceBookingRulesModel from '@/shared/models/space/SpaceBookingRulesModel';

class SpaceBookingRulesForm extends SpaceBookingRulesModel {
  hideAttributes(): string[] {
    return ['id'];
  }
}

export default SpaceBookingRulesForm;
