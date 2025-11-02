import { Channel, StreamChat, Event } from 'stream-chat';
import { computed, ref, Ref, ComputedRef } from '@vue/composition-api';
import uniq from 'lodash/uniqBy';
import { useChatListen } from '@/shared/composables/useChatListen';
import { useChatEffect } from '@/shared/composables/useChatEffect';
import { Undefined } from '@/typings/global';

export const useChatPaginatedChannels = (): {
  channels: Ref<Channel[]>;
  loading: Ref<boolean>;
  loadMore: () => Promise<{ completed: boolean }>;
} => {
  const channels: Ref<Channel[]> = ref([]);
  const page: Ref<number> = ref(0);
  const loading: Ref<boolean> = ref(false);
  const limit: number = 10;
  const offset: ComputedRef<number> = computed(() => limit * page.value);
  let resolver: any = null;

  const loadMore = (): Promise<{ completed: boolean }> => {
    page.value += 1;
    return new Promise(resolve => {
      resolver = resolve;
    });
  };

  useChatListen(
    async (event: Event, chat: Undefined<StreamChat>): Promise<any> => {
      const visible: string = 'channel.visible';

      if (event.type === 'notification.message_new' && event.channel) {
        const hasIndex: number = channels.value.findIndex(
          ({ id }: { id: Undefined<string> }): boolean =>
            event.channel?.id === id
        );
        if (hasIndex >= 0) {
          channels.value.splice(hasIndex, 1);
        }
        const channel: Partial<Channel> = {
          ...event.channel,
          data: {
            id: event.channel.id,
            name: (event.channel as any).name,
            type: event.channel.type,
            cid: event.channel.cid,
            frozen: (event.channel as any).frozen,
            created_by: {
              avatar_link: event.channel.created_by.avatar_link
            }
          },
          state: {
            last_message_at: event.received_at
          }
        };
        return channels.value?.unshift(channel as any);
      }

      if (event.type === visible) {
        const channel = (
          await chat?.queryChannels(
            {
              cid: event.cid
            },
            { last_message_at: -1 },
            { watch: false }
          )
        )?.[0];

        return channel && channels.value?.unshift(channel);
      }
    }
  );

  useChatEffect(
    async (chat: StreamChat, offset): Promise<void> => {
      loading.value = true;
      const nextChannels: Channel[] = await chat.queryChannels(
        {
          members: {
            $in: [chat.user.id]
          }
        },
        { last_message_at: -1 },
        { watch: false, limit, offset: offset }
      );
      channels.value = uniq(
        channels.value.concat(nextChannels),
        ({ id }: { id: Undefined<string> }) => id
      );
      resolver?.({ completed: nextChannels.length < limit });
      loading.value = false;
      if (nextChannels.length < limit) {
        return;
      }
    },
    [offset]
  );

  return {
    channels,
    loading,
    loadMore
  };
};

export type UseChatPaginatedChannelsType = ReturnType<
  typeof useChatPaginatedChannels
>;
