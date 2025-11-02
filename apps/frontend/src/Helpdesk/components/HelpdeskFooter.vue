<template>
  <section class="helpdesk__footer">
    <p>{{ $t('helpdesk.footer.title') }}</p>
    <div class="helpdesk__footer__actions">
      <router-link v-if="user" :to="useGetLocalizedPath(ChatRoutes.CHAT)">
        <WMButton small icon-class-name="fa-solid fa-headset fa-xs">
          <span style="margin-left: 5px">{{
            $t('helpdesk.footer.chat')
          }}</span>
        </WMButton>
      </router-link>
      <a href="mailto:help@asq.global">
        <WMButton small icon-class-name="fa-solid fa-envelope fa-xs">
          <span style="margin-left: 5px">{{
            $t('helpdesk.footer.email')
          }}</span>
        </WMButton>
      </a>
    </div>
  </section>
</template>

<script lang="ts">
import { computed, defineComponent, SetupContext } from '@vue/composition-api';
import { useGetLocalizedPath } from '@/util/globalHelpers';
import { ChatRoutes } from '@/Chat/chat.const';

export default defineComponent({
  computed: {
    ChatRoutes() {
      return ChatRoutes;
    }
  },
  setup(_: any, __: SetupContext) {
    const user = computed<any>(() => globalThis.$store.getters['$_app/user']);

    return {
      user,
      useGetLocalizedPath
    };
  }
});
</script>

<style lang="scss" scoped>
@use 'src/shared/scss/base/var';
@use 'src/shared/scss/base/mixins';

.helpdesk {
  &__footer {
    @include mixins.flex-column-center;
    padding-top: 20px;
    padding-bottom: 20px;

    p {
      @include mixins.font-18px-24lh-Medium;
    }

    &__actions {
      margin-top: 20px;
      @include mixins.flex-center;
      gap: 10px;
    }
  }
}
</style>
