import { StreamChat } from 'stream-chat';
import { ExtractArray, FromPromise, FromRef } from '@/typings/extracts';
import { UseChatType } from '@/shared/composables/useChat';
import { ref, watch, Ref, computed } from '@vue/composition-api';
import equal from 'lodash/isEqual';
import { Nullable } from '@/typings/global';

export const useChatEffect = <
  T extends (chat: StreamChat, ...dep: FromRef<ExtractArray<D>>[]) => any,
  D extends Array<any>
>(
  handler: T,
  dependencies?: D
): Ref<Nullable<FromPromise<ReturnType<T>>>> => {
  const chat: Nullable<UseChatType> = computed(() => {
    return globalThis.$store.getters['$_app/newChat'];
  });
  const result: Ref<Nullable<FromPromise<ReturnType<T>>>> = ref(null);
  const watchers: UseChatType[] = [chat].concat(dependencies ?? []);

  watch(
    watchers,
    async (
      [stream, ...dep] = [] as any,
      [oldStream, ...oldDep] = [] as any
    ): Promise<void> => {
      if (stream && (stream !== oldStream || !equal(dep, oldDep))) {
        const value = handler(stream, ...dep);
        result.value = value instanceof Promise ? await value : value;
      }
    },
    { immediate: true }
  );

  return result;
};

export type UseChatEffectType = ReturnType<typeof useChatEffect>;
