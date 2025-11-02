<template>
  <li v-if="value" class="chat-dialog-item" @click="$emit('select', value)">
    <router-link
      :to="useGetLocalizedPath(`${ChatRoutes.CHAT}/${value.id}`)"
      active-class="chat-dialog-item__link--active"
      class="chat-dialog-item__link"
    >
      <div class="chat-dialog-item__avatar">
        <AvatarViewer
          v-if="value.image"
          :image="value.image"
          :width="40"
          :height="40"
        />
        <i v-else class="fa-solid fa-user fa-lg" />
      </div>
      <div class="chat-dialog-item-info">
        <p class="chat-dialog-item__title">
          {{ value.name }}
        </p>
        <span v-if="value.booking" class="chat-dialog-item__id">
          ID {{ value.booking.booking_id }}
        </span>
      </div>
      <ChatUnreadProvider :channel-id="value.id">
        <template #default="{ channelUnread }">
          <span v-if="!!channelUnread" class="red-dot" />
        </template>
      </ChatUnreadProvider>
    </router-link>
    <i
      class="fa-solid fa-xmark fa-xs chat-dialog-item__remove"
      @click="$emit('remove', value)"
    />
  </li>
</template>

<script lang="ts">
import { defineComponent } from '@vue/composition-api';

import AvatarViewer from '@/Account/components/AvatarViewer.vue';
import { ChatDialog } from '@/Chat/chat.types';
import { ChatRoutes } from '@/Chat/chat.const';
import ChatUnreadProvider from '@/Chat/components/ChatUnreadProvider.vue';
import { useGetLocalizedPath } from '@/util/globalHelpers';

export default defineComponent({
  components: {
    AvatarViewer,
    ChatUnreadProvider
  },
  props: {
    value: {
      type: Object as () => ChatDialog,
      default: null
    }
  },
  setup() {
    return {
      ChatRoutes,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.chat-dialog-item {
  list-style: none;
  position: relative;

  &__link {
    display: flex;
    align-items: center;
    position: relative;
    border-radius: 4px;
    min-height: 34px;
    width: 180px;
    margin-bottom: 5px;
    padding: 14px 40px 14px 14px;
    box-shadow: var.$shadow-dark-2;
    @media #{var.$small} {
      border-radius: 0;
    }

    .red-dot {
      display: inline-block;
      position: absolute;
      width: 10px;
      height: 10px;
      border-radius: 50%;
      background-color: var.$red-1;
      border: var.$border-1-white;
      right: 180px;
      top: 10px;
    }

    &:hover {
      background-color: var.$dark-5;
      box-shadow: var.$shadow-dark-3;
    }
    &--active {
      background-color: var.$blue-4;
      &:hover,
      &:focus {
        background-color: var.$blue-4;
      }
    }
  }

  &__remove {
    background-color: var.$red-3;
    color: var.$red-1;
    border-radius: 50%;
    width: 24px;
    height: 24px;
    text-align: center;
    font-size: 10px;
    line-height: 24px;
    display: none;
    position: absolute;
    top: 50%;
    transform: translateY(-50%);
    right: 14px;
    cursor: pointer;
    @media #{var.$small} {
      display: block;
    }
  }

  &:hover &__remove {
    display: block;
  }

  &__avatar {
    display: flex;
    align-items: center;
    align-content: center;
    justify-content: center;
    border-radius: 50%;
    margin-right: 12px;
    height: 34px;
    width: 34px;
    min-width: 34px;

    i {
      color: var.$blue-1;
    }
  }

  &__title {
    @include mixins.font-16px-22lh-Regular;
    color: var.$dark-1;
  }

  &__id {
    color: var.$dark-3;
    @include mixins.font-12px-18lh-Bold-Upper;
    font-weight: normal;
  }

  &__link--active &__id {
    color: var.$blue-2;
  }

  &__link--active + &__remove {
    display: none;
    @media #{var.$small} {
      display: block;
      color: var.$white;
      background-color: var.$blue-3;
    }
  }
}
</style>
