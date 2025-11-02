import SpaceFacilitiesModel from '@/shared/models/space/SpaceFacilitiesModel';

class SpaceFacilitiesForm extends SpaceFacilitiesModel {
  mandatoryConfirm: boolean;

  constructor(): void {
    super();
    this.mandatoryConfirm = true;
  }

  hideAttributes(): string[] {
    return ['id'];
  }
}

export default SpaceFacilitiesForm;
