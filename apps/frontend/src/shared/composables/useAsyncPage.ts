import { ref, Ref } from '@vue/composition-api';
import EventBus from '@/shared/services/eventBus';
import { EVENTBUS_EVENTS } from '@/shared/const';

export default function useAsyncPage(): {
  dataLoaded: Ref<boolean>;
  callAPIAction: (action: string, param: any) => Promise<any>;
} {
  const dataLoaded: Ref<boolean> = ref(false);

  const callAPIAction = async (action: string, param): Promise<any> => {
    if (action === '$_vendor/initVendor') {
      try {
        const result = await globalThis.$store.dispatch(
          '$_vendor/initVendor',
          param
        );
        dataLoaded.value = true;
        return result;
      } catch (e) {
        dataLoaded.value = true;
        if (e.status !== 404) {
          EventBus.$emit(EVENTBUS_EVENTS.API_ERROR, e);
        }
      }
    } else {
      const result = await globalThis.$store.dispatch(action, param);
      dataLoaded.value = true;
      return result;
    }
  };

  return {
    dataLoaded,
    callAPIAction
  };
}

export type UseAsyncPageReturn = ReturnType<typeof useAsyncPage>;
