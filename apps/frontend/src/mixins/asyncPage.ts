import EventBus from '@/shared/services/eventBus';
import { EVENTBUS_EVENTS } from '@/shared/const';

const asyncPageMixin: any = {
  data(): { dataLoaded: boolean } {
    return {
      dataLoaded: false
    };
  },
  methods: {
    async callAPIAction(action: string, param: any): Promise<any> {
      if (action === '$_vendor/initVendor') {
        try {
          const result = await globalThis.$store.dispatch(
            '$_vendor/initVendor',
            param
          );
          this.dataLoaded = true;
          return result;
        } catch (e: any) {
          this.dataLoaded = true;
          if (e.status !== 404) {
            EventBus.$emit(EVENTBUS_EVENTS.API_ERROR, e);
          }
        }
      } else {
        const result = await globalThis.$store.dispatch(action, param);
        this.dataLoaded = true;
        return result;
      }
    }
  }
};

export default asyncPageMixin;
