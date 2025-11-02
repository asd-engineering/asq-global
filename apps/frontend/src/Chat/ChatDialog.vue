<template>
  <div v-if="channel" class="channel">
    <div v-if="channel.data.booking" class="channel-booking">
      <p class="channel-booking__title">
        {{ $t('chat.thread.booking.title') }}
      </p>
      <router-link
        :to="
          useGetLocalizedPath(
            `${BookingRoutes.BOOKINGS}/${channel.data.booking.booking_id}`
          )
        "
      />
    </div>
    <div ref="messagesRef" class="channel-list">
      <InfiniteLoading
        :identifier="channel ? channel.id : 0"
        direction="top"
        @infinite="onLoadMore"
      >
        <div slot="spinner"></div>
        <div slot="no-more"></div>
      </InfiniteLoading>
      <template v-if="messages && messages.length">
        <ChatMessage
          v-for="message of messages"
          :key="message.id"
          class="channel-list__message"
          :message="message"
          :channel="channel"
          :user="user"
        />
      </template>
      <ChatNoMessages v-else />
    </div>
    <div v-if="typingUserName" class="is-typing">
      {{ $t('chat.thread.is_typing', { name: typingUserName }) }}
    </div>
    <SendMessage @submit="sendMessage" @typing="handleTyping" />
  </div>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  watch,
  SetupContext
} from '@vue/composition-api';
import {
  useChatChannel,
  UseChatChannelType
} from '@/shared/composables/useChatChannel';
import ChatMessage from '@/Chat/components/ChatMessage.vue';
import SendMessage from '@/Chat/components/SendMessage.vue';
import { BookingRoutes } from '@/Booking/booking.const';
import ChatNoMessages from '@/Chat/components/ChatNoMessages.vue';
import InfiniteLoading from 'vue-infinite-loading';
import { MessageResponse } from 'stream-chat';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Undefined } from '@/typings/global';

const MESSAGES_LIMIT = 25;

export default defineComponent({
  components: {
    ChatMessage,
    SendMessage,
    ChatNoMessages,
    InfiniteLoading
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const chatId = ref<string>('');
    const messagesRef = ref<Undefined<HTMLDivElement>>(undefined);
    const typingUserName = ref<string>('');
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    /**
     * Watch changes of the chat ID in the route params
     */
    watch(
      () => root.$route.params.chatId,
      () => {
        if (root.$route.params.chatId) {
          chatId.value = root.$route.params.chatId;
        }
      },
      { immediate: true }
    );

    const prevMessages = ref<MessageResponse>([]);
    const channel: UseChatChannelType = useChatChannel(chatId);
    const messages = computed(() =>
      prevMessages.value.concat(channel.value?.state.messages || [])
    );

    watch(
      () => messages.value[messages.value.length - 1],
      (message, oldMessage) => {
        if (message?.id !== oldMessage?.id) {
          channel?.value?.markRead();
          messagesRef.value?.scrollTo(0, messagesRef?.value.scrollHeight);
        }
      },
      { immediate: true }
    );

    /**
     * Handle channel typing event.
     * https://getstream.io/chat/docs/react/typing_indicators/?language=js
     * Shows somebody is typing text when any of the channel members starts typing a message.
     */
    const handleTyping = async (): void => {
      await channel.value?.keystroke();

      // https://getstream.io/chat/docs/react/typing_indicators/?language=js
      // start typing event handling
      channel.value?.on('typing.start', event => {
        if (Number(event.user.account_id) !== user.value.account_id) {
          typingUserName.value = event.user.name;
        }
      });

      // stop typing event handling
      channel.value?.on('typing.stop', () => {
        typingUserName.value = '';
      });
    };

    const sendMessage = (message: string) => {
      const space = !channel.value?.state.messages.length
        ? channel?.value?.data?.space
        : undefined;
      const venue = !channel.value?.state.messages.length
        ? channel?.value?.data?.venue
        : undefined;
      channel.value?.sendMessage({
        text: message,
        space,
        venue
      });

      // Send stop typing indicator
      // https://getstream.io/chat/docs/react/typing_indicators/?language=js
      channel.value?.stopTyping();
    };
    const onLoadMore = async state => {
      const lastMessage = channel.value?.state?.messages[0];
      const channelResult = await channel.value?.query({
        messages: { limit: MESSAGES_LIMIT, id_lt: lastMessage?.id }
      });
      state.loaded();
      if (Number(channelResult?.messages?.length) < MESSAGES_LIMIT) {
        return state.complete();
      }

      prevMessages.value.unshift(channelResult?.messages);
    };
    return {
      channel,
      messages,
      messagesRef,
      typingUserName,
      user,
      BookingRoutes,
      handleTyping,
      onLoadMore,
      sendMessage,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.channel {
  height: calc(100vh - 62px);
  display: flex;
  flex-direction: column;
  position: relative;
  @media #{var.$small} {
    height: 100%;
  }
  &-booking {
    box-sizing: border-box;
    display: flex;
    align-items: center;
    justify-content: space-between;
    padding: 14px 33px;
    border-bottom: var.$border-1-dark-4;
    background-color: var.$white;
    @media #{var.$small} {
      padding: 13px 16px;
      border-top: var.$border-1-dark-4;
      border-bottom: 0;
      position: absolute;
      bottom: 52px;
      width: 100%;
    }

    &__title {
      @include mixins.font-14px-20lh-Regular;
      font-weight: 500;
      color: var.$dark-2;
      @media #{var.$small} {
        font-weight: normal;
        color: var.$dark-3;
      }
    }
    a {
      flex-shrink: 0;
    }
  }
  &-list {
    flex-grow: 1;
    padding: 30px 20px;
    overflow: auto;
    height: 100%;
    &__message {
      margin-bottom: 34px;
    }
  }

  .is-typing {
    padding: 30px 20px;
    font-style: italic;
  }
}
</style>
