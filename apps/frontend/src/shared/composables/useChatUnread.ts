import { computed, ref, Ref } from '@vue/composition-api';
import { useChatListen } from '@/shared/composables/useChatListen';
import { Event } from 'stream-chat';
import { Undefined } from '@/typings/global';

export const useChatUnread = (
  channelId?: string
): {
  unread: Ref<number>;
  channelUnread: Ref<Undefined<number>>;
} => {
  const channelUnread: Ref<Undefined<number>> = ref(0);
  const unread: Ref<number> = ref(0);

  useChatListen((event: Event): void => {
    if (event.total_unread_count !== undefined) {
      unread.value = event.total_unread_count;
      if (channelId && channelId === event.channel_id) {
        channelUnread.value = event.unread_channels;
      }
    }
    if (event.me) {
      unread.value = event.me.total_unread_count;
      if (channelId && channelId === event.channel_id) {
        channelUnread.value = event.me.unread_channels;
      }
    }
  });

  return {
    unread: computed(() => unread.value),
    channelUnread: computed(() => channelUnread.value)
  };
};

export type UseChannelUnreadType = ReturnType<typeof useChatUnread>;
