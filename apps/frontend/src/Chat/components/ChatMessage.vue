<template>
  <div v-if="message" :class="['chat-message', { reply: !isYou }]">
    <div class="chat-message__avatar">
      <AvatarViewer
        :image="message.user.avatar_link"
        :width="40"
        :height="40"
      />
      <div
        v-if="user && user.chat_user_id !== message.user.id"
        :class="['online-status', { online: isOnline, offline: !isOnline }]"
      ></div>
    </div>
    <div :class="['chat-message__content', { reply: !isYou }]">
      <ChatSpace v-if="message.space" :id="message.space.space_id" />
      <ChatVenue v-if="message.venue" :id="message.venue.venue_id" />
      <p class="chat-message__text">{{ message.text }}</p>
      <p class="chat-message__sender">
        <span class="chat-message__sender-name">{{ message.user.name }}</span>
        <span
          v-if="message.user.account_role === 'admin'"
          class="chat-message__sender-support"
        >
          ({{ $t('chat.dialogs.support') }})
        </span>
      </p>
      <p class="chat-message__date">
        {{ message.created_at | moment('llll') }}
      </p>
      <p v-if="!isMessageRead && isYou" class="chat-message__read">
        {{ $t('chat.dialogs.is_read') }}
      </p>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref, computed } from '@vue/composition-api';
import { MessageResponse, Channel } from 'stream-chat';
import AvatarViewer from '@/Account/components/AvatarViewer.vue';
import ChatSpace from '@/Chat/components/ChatSpace.vue';
import ChatVenue from '@/Chat/components/ChatVenue.vue';
import { Maybe } from '@/generated-types/graphql.types';

export default defineComponent({
  components: {
    AvatarViewer,
    ChatSpace,
    ChatVenue
  },
  props: {
    message: {
      type: Object as () => MessageResponse,
      default: null
    },
    channel: {
      type: Object as () => Maybe<Channel>,
      default: null
    },
    user: {
      type: Object as () => any,
      default: null
    }
  },
  setup(props: any) {
    const isOnline = ref<boolean>(false);

    const messageUserChatId: string = props.message?.user?.id;
    const channelMembers = props.channel?.state?.members;
    isOnline.value = channelMembers[messageUserChatId]?.user?.online;

    const isYou = computed(
      () =>
        Number(props.user?.account_id) ===
        Number(props.message?.user?.account_id)
    );

    /**
     * Check if message is read by the recipients
     * Message is seen when the recipient `last_read` is greater or equal than the message `created_at`
     * https://getstream.io/chat/docs/react/unread_channel/?language=js
     * @returns {boolean}
     */
    const isMessageRead = computed(() => {
      const _users = props.channel?.state?.read;
      const messageCreatedAt = props.message?.created_at;
      for (const _user in _users) {
        if (
          Number(_users[_user].user.account_id) ===
          Number(props.user?.account_id)
        ) {
          // skip current user
          continue;
        }

        if (_users[_user].last_read >= messageCreatedAt) {
          return true;
        }
      }
      return false;
    });

    props.channel?.on(event => {
      const watchingUserId = event?.user?.id;
      if (
        watchingUserId === messageUserChatId &&
        event.type === 'user.watching.start'
      ) {
        isOnline.value = true;
      } else if (
        watchingUserId === messageUserChatId &&
        event.type === 'user.watching.stop'
      ) {
        isOnline.value = false;
      }
    });

    return {
      isMessageRead,
      isOnline,
      isYou
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.chat-message {
  display: flex;
  justify-content: flex-end;
  width: 100%;

  &.reply {
    justify-content: flex-start !important;
  }

  &__content {
    max-width: 70%;
    text-align: left;

    &.reply {
      text-align: right;
    }
  }

  &__text {
    border-radius: 4px;
    padding: 12px 15px;
    @include mixins.font-16px-22lh-Regular;
    border: var.$border-2-dark-4;
    margin-bottom: 8px;
    word-break: break-word;
    display: inline-block;
    white-space: pre-line;
  }

  &__date,
  &__read,
  &__sender {
    @include mixins.font-12px-16lh-Regular;
    color: var.$dark-3;
  }

  &__avatar {
    margin: 0 12px 12px;
    height: 34px;
    width: 34px;
    @media #{var.$small} {
      display: none;
    }

    .online-status {
      position: relative;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      border: var.$border-1-white;
      right: -20px;
      top: -10px;
    }

    .online {
      background-color: var.$green-4;
    }
    .offline {
      background-color: var.$red-1;
    }
  }
}
</style>
