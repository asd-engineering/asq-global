<template>
  <main class="chat">
    <ChatNoMessages
      v-if="channels && !channels.length && !loading"
      :has-support-button="true"
      @support-called="
        openSupportChat();
        startLoader();
      "
    />
    <section
      v-else
      :class="['chat-dialogs', { 'chat-dialogs--opened': dialogsOpened }]"
    >
      <div
        v-if="$mq && $mq.phone"
        class="chat-dialogs-active"
        @click="dialogsOpened = !dialogsOpened"
      >
        <div v-if="dialog" class="chat-dialogs-active__item">
          <div class="chat-dialogs-active__avatar">
            <AvatarViewer :image="dialog.image" :width="40" :height="40" />
          </div>
          <div class="chat-dialogs-active-info">
            <p class="chat-dialogs-active__title">
              {{ dialog.name }}
            </p>
            <span v-if="dialog.booking" class="chat-dialogs-active__id">
              ID {{ dialog.booking.booking_id }}
            </span>
          </div>
        </div>
        <p v-else class="chat-dialogs-active__title">
          {{ $t('chat.dialogs.select') }}
        </p>
        <i
          :class="[
            {
              'fa-solid fa-chevron-down fa-xs': !dialogsOpened,
              'fa-solid fa-chevron-up fa-xs': dialogsOpened
            }
          ]"
        />
      </div>
      <div
        v-if="dialogsOpened || ($mq && !$mq.phone)"
        class="chat-dialogs-list"
      >
        <div class="chat-dialogs-heading">
          <p class="chat-dialogs__title">{{ $t('chat.dialogs.title') }}</p>
          <Access :role="[UserRoleState.Booker, UserRoleState.Vendor]">
            <WMButton
              small
              class="accent support-chat-button"
              icon-class-name="fa-solid fa-headset fa-xs"
              @click="
                openSupportChat();
                startLoader();
              "
            >
              <span style="margin-left: 5px">{{
                $t('chat.dialogs.support')
              }}</span>
            </WMButton>
          </Access>
        </div>
        <ul class="chat-dialogs__list">
          <Dialog
            v-for="d in dialogs"
            :key="d.id"
            :value="d"
            @select="closeDialogs"
            @remove="toRemove = $event"
          />
          <InfiniteLoading
            v-if="isSupportChatLoading"
            spinner="default"
          ></InfiniteLoading>
          <InfiniteLoading @infinite="onLoadMore">
            <div slot="no-more"></div>
          </InfiniteLoading>
        </ul>
      </div>
    </section>
    <section v-if="channels.length" class="chat-thread">
      <router-view />
    </section>
    <WMModal v-model="toRemove" class="chat-remove-modal">
      <h1>{{ $t('chat.dialogs.remove.title') }}</h1>
      <p>{{ $t('chat.dialogs.remove.description') }}</p>
      <div class="chat-remove-modal-actions">
        <WMButton small color="danger" @click="onRemove(toRemove)">
          {{ $t('chat.dialogs.remove.actions.remove') }}
        </WMButton>
        <WMButton color="accent" ghost small @click="toRemove = null">
          {{ $t('chat.dialogs.remove.actions.cancel') }}
        </WMButton>
      </div>
    </WMModal>
  </main>
</template>

<script lang="ts">
import {
  computed,
  defineComponent,
  ref,
  SetupContext
} from '@vue/composition-api';
import InfiniteLoading from 'vue-infinite-loading';
import { apolloClient } from '@/main';
import {
  SupportChatDocument,
  UserRoleState
} from '@/generated-types/graphql.types';
import Access from '@/components/Access.vue';
import AvatarViewer from '@/Account/components/AvatarViewer.vue';
import {
  useChatPaginatedChannels,
  UseChatPaginatedChannelsType
} from '@/shared/composables/useChatPaginatedChannels';
import Dialog from '@/Chat/components/Dialog.vue';
import ChatNoMessages from '@/Chat/components/ChatNoMessages.vue';
import { ChatDialog } from '@/Chat/chat.types';
import { ChatRoutes } from '@/Chat/chat.const';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { Nullable } from '@/typings/global';

export default defineComponent({
  components: {
    Dialog,
    InfiniteLoading,
    ChatNoMessages,
    Access,
    AvatarViewer
  },
  setup(_: any, context: SetupContext) {
    const { root } = context;
    const { channels, loadMore, loading }: UseChatPaginatedChannelsType =
      useChatPaginatedChannels();
    const dialogsOpened = ref<boolean>(false);
    const toRemove = ref<Nullable<ChatDialog>>(null);
    const dialogs = computed(() => {
      const data = channels.value
        .sort(
          (a, b) =>
            Date.parse(b.state.last_message_at) -
            Date.parse(a.state.last_message_at)
        )
        .map(({ data }) => ({
          id: data?.id,
          space: data?.space,
          booking: data?.booking,
          venue: data?.venue,
          name: data?.name,
          image: data?.created_by?.avatar_link
        }));

      // Redirect to the first dialog from the list (if any) from the /chat page
      if (data[0] && !root.$route.params.chatId) {
        globalThis.$router.push(
          useGetLocalizedPath(`${ChatRoutes.CHAT}/${data[0].id}`)
        );
      }

      return data;
    });
    const isSupportChatLoading = ref<boolean>(false);

    const closeDialogs = () => {
      if (root.$mq?.phone) {
        dialogsOpened.value = false;
      }
    };

    const dialog = computed(() => {
      if (!root.$mq?.phone) {
        return null;
      }

      return dialogs.value?.find(({ id }) => root.$route.params.chatId === id);
    });

    const onLoadMore = async state => {
      const { completed } = await loadMore();
      state.loaded();
      if (completed) {
        state.complete();
      }
    };

    const onRemove = (dialog: ChatDialog): void => {
      const channelIndex = channels.value.findIndex(
        ({ id }) => dialog.id === id
      );
      const prevChannelIndex = channelIndex ? channelIndex - 1 : -1;
      const prevChannel = channels.value[prevChannelIndex];

      if (channelIndex !== undefined) {
        channels.value[channelIndex]?.hide();
        channels.value.splice(channelIndex, 1);
      }
      toRemove.value = null;

      // navigate user to the previous dialog if exists, to the main chat page otherwise
      globalThis.$router.push(
        useGetLocalizedPath(
          prevChannel ? `${ChatRoutes.CHAT}/${prevChannel.id}` : ChatRoutes.CHAT
        )
      );
    };

    const startLoader = (): void => {
      isSupportChatLoading.value = true;
    };

    const openSupportChat = async () => {
      const { data, errors } = await apolloClient.query({
        query: SupportChatDocument,
        // Client cache disabled for this query.
        // Although the server response is the same every time,
        // additional calls are mandatory to trigger server-side channel event hooks
        fetchPolicy: 'no-cache'
      });

      if (!errors && data?.get_chat) {
        isSupportChatLoading.value = false;
        const supportChatId = data.get_chat.channel_id;
        const chatId = computed<string>(() => root.$route.params.chatId);

        if (chatId.value !== supportChatId) {
          globalThis.$router.push(
            useGetLocalizedPath(`${ChatRoutes.CHAT}/${supportChatId}`)
          );
        }
        closeDialogs();
      }
    };

    return {
      channels,
      dialog,
      dialogs,
      dialogsOpened,
      isSupportChatLoading,
      loading,
      toRemove,
      UserRoleState,
      closeDialogs,
      onLoadMore,
      onRemove,
      openSupportChat,
      startLoader
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.chat {
  display: flex;
  flex: 1;

  &-remove-modal {
    h1 {
      margin-bottom: 6px;
    }
    p {
      @include mixins.font-18px-24lh-Regular;
      color: var.$dark-2;
    }
    &-actions {
      margin-top: 18px;
      display: flex;
      align-items: center;
      justify-content: center;
      * {
        margin: 0 5px;
      }
    }
  }
  @media #{var.$small} {
    flex-direction: column;
    height: calc(100vh - 62px);
  }
  &-dialogs {
    position: relative;
    @media #{var.$small} {
      &--opened {
        overflow: hidden;
        min-height: calc(100vh - 62px);
      }
    }
    &-heading {
      display: flex;
      justify-content: center;
      .support-chat-button {
        margin: 10px;
        &::v-deep img {
          position: relative;
          padding-right: 5px;
          left: -7px;
        }
      }
    }
    &-list {
      flex-shrink: 2;
      box-sizing: border-box;
      height: calc(100vh - 62px);
      overflow-y: auto;
      width: 100%;
      padding: 30px 0 30px 28px;
      @media #{var.$small} {
        padding: 17px 0;
        height: calc(100% - 60px);
        background-color: var.$white;
        z-index: 2;
      }
    }
    &-active {
      display: flex;
      align-items: center;
      justify-content: space-between;
      padding: 14px 16px;
      border-bottom: var.$border-1-dark-4;
      box-shadow: var.$shadow-dark-1;
      &__item {
        display: flex;
        align-items: center;
      }
      &__avatar {
        margin-right: 12px;
        border-radius: 50%;
        height: 34px;
        width: 34px;
        min-width: 34px;
      }
      &__title {
        @include mixins.font-16px-22lh-Regular;
        color: var.$dark-1;
      }
      &__id {
        color: var.$blue-2;
        @include mixins.font-12px-18lh-Bold-Upper;
        font-weight: normal;
      }
    }
    &__title {
      margin: 18px 0;
      @include mixins.font-14px-20lh-Regular;
      padding-left: 10px;
      color: var.$dark-3;
    }
  }
  &-thread {
    flex-shrink: 1;
    width: 100%;
    border-right: var.$border-1-dark-4;
    border-left: var.$border-1-dark-4;
    @media #{var.$small} {
      height: 100%;
      overflow: hidden;
      border: 0;
      margin-bottom: 25px;
    }
  }
}
</style>
