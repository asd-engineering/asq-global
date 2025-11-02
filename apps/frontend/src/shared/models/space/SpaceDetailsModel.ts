import BaseForm from '@/shared/models/BaseForm';

class SpaceDetailsModel extends BaseForm {
  accessInstructions: string;
  activities: any[];
  address: string;
  description: string;
  features: any;
  id: string;
  images: any[];
  isActive: boolean;
  name: string;
  slug: string;
  venueId: string;

  constructor() {
    super();
    this.id = '';
    this.venueId = null;
    this.name = '';
    this.address = '';
    this.description = '';
    this.accessInstructions = '';
    this.images = [];
    this.activities = [];
    this.features = {};
    this.isActive = false;
    this.slug = '';
  }

  apiAttributes(): Record<string, string> {
    return {
      id: 'space_id',
      venueId: 'venue_id',
      name: 'internal_name',
      address: 'address',
      description: 'space_description',
      accessInstructions: 'access_instructions',
      images: 'space_images',
      activities: 'space_categories',
      isActive: 'is_active',
      slug: 'space_url'
    };
  }
}

export default SpaceDetailsModel;
