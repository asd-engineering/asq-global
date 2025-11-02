import {
  useChatEffect,
  UseChatEffectType
} from '@/shared/composables/useChatEffect';
import { Channel, StreamChat } from 'stream-chat';
import { useChatListen } from '@/shared/composables/useChatListen';

export const useChannels = (
  offset: number = 0,
  limit: number = 15
): UseChatEffectType => {
  const channels: UseChatEffectType = useChatEffect(
    async (chat: StreamChat): Promise<Channel[]> =>
      await chat.queryChannels(
        {
          members: {
            $in: [chat.user.id]
          }
        },
        { last_message_at: -1 },
        { watch: false, limit, offset }
      )
  );

  useChatListen(async (event: Event): Promise<any> => {
    const type: string = 'notification.added_to_channel';
    if (event.type === type && event.channel) {
      const channel: Partial<Channel> = {
        ...event.channel,
        data: {
          id: event.channel.id,
          name: (event.channel as any).name,
          type: event.channel.type,
          cid: event.channel.cid,
          frozen: (event.channel as any).frozen
        }
      };
      /** TODO: fetch channel instead of adding from event */
      return channels.value?.unshift(channel as any);
    }
  });

  return channels;
};
