<template>
  <div>
    <slot :unread="unread" :channel-unread="channelUnread" />
  </div>
</template>

<script lang="ts">
import { defineComponent, watch, SetupContext } from '@vue/composition-api';
import {
  useChatUnread,
  UseChannelUnreadType
} from '@/shared/composables/useChatUnread';

export default defineComponent({
  props: {
    channelId: {
      type: String,
      default: ''
    }
  },
  setup(props: any, context: SetupContext) {
    const { emit } = context;
    const { unread, channelUnread }: UseChannelUnreadType = useChatUnread(
      props.channelId
    );

    watch(
      () => unread.value,
      () => {
        emit('has-new-messages', unread.value);
      },
      { immediate: true }
    );

    return {
      channelUnread,
      unread
    };
  }
});
</script>
