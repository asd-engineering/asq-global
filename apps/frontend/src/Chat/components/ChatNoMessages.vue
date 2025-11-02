<template>
  <div class="chat-no-messages">
    <h2>{{ $t('chat.empty.title') }}</h2>
    <div class="chat-no-messages__user">
      <p>
        {{ $t('chat.empty.description') }}
      </p>
      <WMButton
        v-if="hasSupportButton"
        small
        icon-class-name="fa-solid fa-comment fa-xs"
        @click="
          callSupport();
          startLoader();
        "
      >
        <span style="margin-left: 5px">{{
          $t('chat.empty.actions.go_to_support')
        }}</span>
      </WMButton>
      <div v-if="isLoading" class="loader"></div>
    </div>
  </div>
</template>

<script lang="ts">
import { defineComponent, ref } from '@vue/composition-api';
import { UserRoleState } from '@/generated-types/graphql.types';

export default defineComponent({
  props: {
    hasSupportButton: {
      type: Boolean,
      default: false
    }
  },
  setup(_, { emit }) {
    const callSupport = () => {
      emit('support-called');
    };
    const isLoading = ref<boolean>(false);

    const startLoader = (): void => {
      isLoading.value = true;
    };

    return {
      isLoading,
      UserRoleState,
      callSupport,
      startLoader
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/mixins';
@use 'src/shared/scss/base/var';

.loader {
  margin-top: 20px;
  border: 15px solid var.$gray-border;
  border-top: 15px solid var.$blue-1;
  border-radius: 50%;
  width: 70px;
  height: 70px;
  animation: spin 2s linear infinite;
}
@keyframes spin {
  0% {
    transform: rotate(0deg);
  }
  100% {
    transform: rotate(360deg);
  }
}
.chat-no-messages {
  height: 100%;
  width: 100%;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  @media #{var.$small} {
    justify-content: flex-start;
    margin-top: 50px;
  }
  h2 {
    text-align: center;
  }
  p {
    margin-top: 15px;
    @include mixins.font-18px-24lh-Regular;
    color: var.$dark-2;
    text-align: center;
  }
  img {
    max-width: 100%;
    @media #{var.$small} {
      max-width: 80%;
    }
  }
  &__user {
    text-align: center;
    display: flex;
    flex-direction: column;
    align-items: center;
    button {
      margin-top: 10px;
    }
  }
}
</style>
