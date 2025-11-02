import { computed, ref, Ref, watch } from '@vue/composition-api';
import { UseChatType } from '@/shared/composables/useChat';
import { Channel, StreamChat } from 'stream-chat';
import { Nullable, Undefined } from '@/typings/global';

export const useChatChannel = (
  channelId: Ref<string>
): Ref<Nullable<Channel>> => {
  const chat: Nullable<UseChatType> = computed(() => {
    return globalThis.$store.getters['$_app/newChat'];
  });
  const channel: Ref<Nullable<Channel>> = ref(null);

  watch(
    [channelId, chat],
    async (
      [currentId, currentChat]: [string, Nullable<StreamChat>],
      [prevId, prevChat] = []
    ): Promise<void> => {
      if (prevId === currentId && currentChat === prevChat) {
        return;
      }

      /** Get channel by ID */
      let channels: Undefined<Promise<Channel[]>> =
        await currentChat?.queryChannels(
          {
            id: currentId
          },
          { last_message_at: -1 },
          { watch: true }
        );
      if (!channels?.[0]) {
        /** If there is no available channel try to get hidden one */
        channels = await currentChat?.queryChannels(
          {
            id: currentId,
            hidden: true
          },
          { last_message_at: -1 },
          { watch: true }
        );

        /** Show hidden channel */
        if (channels?.[0]) {
          channels?.[0].show();
        }
      }
      channel.value = channels?.[0];
    },
    { immediate: true }
  );

  return channel;
};

export type UseChatChannelType = ReturnType<typeof useChatChannel>;
