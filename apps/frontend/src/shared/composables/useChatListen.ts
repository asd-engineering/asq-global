import { Event, EventHandler, StreamChat } from 'stream-chat';
import { onUnmounted, ref, Ref } from '@vue/composition-api';
import {
  useChatEffect,
  UseChatEffectType
} from '@/shared/composables/useChatEffect';

export const useChatListen = <
  T extends (event: Event, chat?: StreamChat) => void
>(
  handler: T
): Ref<ReturnType<EventHandler>> => {
  const values: Ref<ReturnType<EventHandler>> = ref(null);

  const listener = (...args: T): void => {
    values.value = handler(...args);
  };

  const chat: UseChatEffectType = useChatEffect((chat: StreamChat) => {
    chat.on((event: Event) => listener(event, chat));
    return chat;
  });

  onUnmounted((): void => {
    chat.value?.off(listener);
  });

  return values;
};
